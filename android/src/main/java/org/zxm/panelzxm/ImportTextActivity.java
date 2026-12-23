package org.zxm.panelzxm;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

public final class ImportTextActivity extends Activity {
    private static final int PICK_TEXT = 2288;
    private static final int MAX_BYTES = 512 * 1024;
    private static volatile String importedText;
    private static volatile String importError;
    private static volatile boolean finished;

    public static void open(Activity activity) {
        importedText = null;
        importError = null;
        finished = false;
        activity.startActivity(new Intent(activity, ImportTextActivity.class));
    }

    public static String takeText() {
        String value = importedText;
        importedText = null;
        return value;
    }

    public static String takeError() {
        String value = importError;
        importError = null;
        return value;
    }

    public static boolean isFinished() {
        return finished;
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("text/plain");
        startActivityForResult(intent, PICK_TEXT);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == PICK_TEXT && resultCode == RESULT_OK && data != null) {
            Uri uri = data.getData();
            if (uri != null) {
                try (InputStream input = getContentResolver().openInputStream(uri);
                     ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                    if (input == null) throw new IllegalStateException("Could not read the selected file.");
                    byte[] buffer = new byte[8192];
                    int count;
                    while ((count = input.read(buffer)) != -1) {
                        if (output.size() + count > MAX_BYTES) {
                            throw new IllegalArgumentException("Text files must be 512 KiB or smaller.");
                        }
                        output.write(buffer, 0, count);
                    }
                    importedText = output.toString(StandardCharsets.UTF_8.name());
                } catch (Exception exception) {
                    importError = exception.getMessage() == null ? "Could not import the selected file." : exception.getMessage();
                }
            }
        }
        finished = true;
        finish();
    }
}
