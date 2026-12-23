package org.zxm.panelzxm;

import android.content.Context;
import android.content.pm.PackageManager;
import android.view.Display;
import android.view.WindowManager;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

import rikka.shizuku.Shizuku;

public final class ShizukuBridge {
    private static final int REQUEST_CODE = 2287;
    private static final Set<String> ALLOWED = new HashSet<>(Arrays.asList(
            "peak_refresh_rate", "min_refresh_rate", "pointer_speed"
    ));

    private ShizukuBridge() {}

    public static String state(Context context) {
        boolean installed;
        try {
            context.getPackageManager().getPackageInfo("moe.shizuku.privileged.api", 0);
            installed = true;
        } catch (PackageManager.NameNotFoundException exception) {
            installed = false;
        }
        if (!installed) return "not_installed";
        try {
            if (!Shizuku.pingBinder()) return "service_stopped";
            if (Shizuku.checkSelfPermission() != PackageManager.PERMISSION_GRANTED) {
                return "permission_denied";
            }
            return "ready";
        } catch (RuntimeException exception) {
            return "service_stopped";
        }
    }

    public static void requestPermission() {
        if (Shizuku.pingBinder()) Shizuku.requestPermission(REQUEST_CODE);
    }

    public static float maxRefreshRate(Context context) {
        try {
            WindowManager manager = (WindowManager) context.getSystemService(Context.WINDOW_SERVICE);
            Display display = manager.getDefaultDisplay();
            float maximum = 0f;
            for (Display.Mode mode : display.getSupportedModes()) {
                maximum = Math.max(maximum, mode.getRefreshRate());
            }
            return maximum;
        } catch (RuntimeException exception) {
            return 0f;
        }
    }

    public static String readSetting(String key) {
        if (!ALLOWED.contains(key)) return result(false, -1, "", "Key is not allowlisted.", null);
        return command(new String[]{"settings", "get", "system", key}, key, null, false);
    }

    public static String writeSetting(String key, String value) {
        if (!ALLOWED.contains(key)) return result(false, -1, "", "Key is not allowlisted.", null);
        if (value == null || !value.matches("-?[0-9]+(?:\\.[0-9]+)?")) {
            return result(false, -1, "", "Value must be numeric.", null);
        }
        if ("pointer_speed".equals(key) && !value.matches("-?[0-9]+")) {
            return result(false, -1, "", "Pointer speed must be an integer from -7 to 7.", null);
        }
        try {
            double number = Double.parseDouble(value);
            if ("pointer_speed".equals(key)
                    && (number < -7 || number > 7 || number != Math.rint(number))) {
                return result(false, -1, "", "Pointer speed must be an integer from -7 to 7.", null);
            }
            if ("peak_refresh_rate".equals(key) && (number < 30 || number > 240)) {
                return result(false, -1, "", "Peak refresh rate must be from 30 to 240 Hz.", null);
            }
            if ("min_refresh_rate".equals(key) && (number < 0 || number > 240)) {
                return result(false, -1, "", "Minimum refresh rate must be from 0 to 240 Hz.", null);
            }
        } catch (NumberFormatException exception) {
            return result(false, -1, "", "Value must be numeric.", null);
        }
        return command(new String[]{"settings", "put", "system", key, value}, key, value, false);
    }

    public static String deleteSetting(String key) {
        if (!ALLOWED.contains(key)) return result(false, -1, "", "Key is not allowlisted.", null);
        return command(new String[]{"settings", "delete", "system", key}, key, null, true);
    }

    private static String command(String[] arguments, String key, String expected, boolean expectMissing) {
        Process process = null;
        StringBuilder stdout = new StringBuilder();
        StringBuilder stderr = new StringBuilder();
        try {
            process = Shizuku.newProcess(arguments, null, null);
            readLines(process.getInputStream(), stdout);
            readLines(process.getErrorStream(), stderr);
            int exitCode = process.waitFor();
            if (exitCode != 0) return result(false, exitCode, stdout.toString(), stderr.toString(), null);

            Process verify = Shizuku.newProcess(new String[]{"settings", "get", "system", key}, null, null);
            StringBuilder actualOutput = new StringBuilder();
            StringBuilder verifyError = new StringBuilder();
            readLines(verify.getInputStream(), actualOutput);
            readLines(verify.getErrorStream(), verifyError);
            int verifyCode = verify.waitFor();
            String actual = actualOutput.toString().trim();
            if (verifyCode != 0) {
                return result(false, verifyCode, stdout.toString(), verifyError.toString(), actual);
            }
            boolean verified = expectMissing ? actual.isEmpty() || "null".equalsIgnoreCase(actual)
                    : expected == null || expected.equals(actual);
            return result(verified, exitCode, stdout.toString(),
                    verified ? stderr.toString() : "Read-back did not match the requested value.", actual);
        } catch (Exception exception) {
            String message = exception.getMessage() == null ? exception.getClass().getSimpleName() : exception.getMessage();
            return result(false, -1, stdout.toString(), message, null);
        } finally {
            if (process != null) process.destroy();
        }
    }

    private static void readLines(java.io.InputStream stream, StringBuilder destination) throws Exception {
        BufferedReader reader = new BufferedReader(new InputStreamReader(stream, StandardCharsets.UTF_8));
        String line;
        while ((line = reader.readLine()) != null) {
            if (destination.length() > 4096) break;
            if (destination.length() > 0) destination.append('\n');
            destination.append(line);
        }
        reader.close();
    }

    private static String result(boolean ok, int exitCode, String stdout, String stderr, String actual) {
        JSONObject value = new JSONObject();
        try {
            value.put("ok", ok);
            value.put("exit_code", exitCode);
            value.put("stdout", stdout);
            value.put("stderr", stderr);
            value.put("actual", actual == null ? JSONObject.NULL : actual);
            return value.toString();
        } catch (JSONException exception) {
            return "{\"ok\":false,\"stderr\":\"Could not encode bridge result\"}";
        }
    }
}
