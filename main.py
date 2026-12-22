# -*- coding: utf-8 -*-
"""PANEL ZXM PREMIUM - redesigned Kivy interface.
Aim/MISC options are local UI preferences; they do not modify games or system settings.
"""
import os, json, random
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.graphics import Color, Ellipse, RoundedRectangle, Line
from kivy.properties import BooleanProperty, ListProperty
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput
from kivy.uix.behaviors import ButtonBehavior
from kivy.animation import Animation

APP_NAME = "PANEL ZXM PREMIUM"
BLUE=(0.04,0.52,1,1); CYAN=(0.15,0.82,1,1)
BG=(0.018,0.035,0.075,1); PANEL=(0.035,0.075,0.14,0.97)
OPTIONS_AIM=[("Aim Assist","Improve aim accuracy","◎"),("Aimbot","Auto aim feature","A"),("Aim FOV","Field of view control","⌗"),("Aim Speed","Aim response speed","⚡"),("Aim Smooth","Smoothing preference","S")]
OPTIONS_MISC=[("High FPS","120 FPS preference","⚡"),("Game Booster","Gaming optimization preference","G"),("Touch Boost","Touch response preference","T"),("Disable Logs","Log preference","D"),("Crosshair","Center marker preview","＋"),("FPS Counter","FPS indicator preference","F"),("Ping Monitor","Network monitor preference","P")]
TEXT={"English":{"save":"Save Settings","saved":"Settings saved","settings":"SETTINGS","device":"DEVICE INFORMATION","theme":"Theme","language":"Language","dark":"Dark","light":"Light","system":"System","animations":"Background animation","keep":"Keep screen on","reset":"Reset settings","reset_done":"Settings reset"},"فارسی":{"save":"ذخیره تنظیمات","saved":"تنظیمات ذخیره شد","settings":"تنظیمات","device":"مشخصات دستگاه","theme":"پوسته","language":"زبان","dark":"تیره","light":"روشن","system":"سیستمی","animations":"انیمیشن پس‌زمینه","keep":"روشن ماندن صفحه","reset":"بازنشانی تنظیمات","reset_done":"تنظیمات بازنشانی شد"}}

def device_model():
    try:
        from jnius import autoclass
        B=autoclass('android.os.Build')
        return (str(B.MANUFACTURER)+' '+str(B.MODEL)).strip()
    except Exception: return 'Android device'

def card_canvas(widget, color=PANEL, radius=dp(18), outline=(0.12,0.40,0.68,0.42)):
    with widget.canvas.before:
        Color(*color); widget._bg=RoundedRectangle(pos=widget.pos,size=widget.size,radius=[radius])
        Color(*outline); widget._line=Line(rounded_rectangle=(widget.x,widget.y,widget.width,widget.height,radius),width=1)
    def upd(*_):
        widget._bg.pos=widget.pos; widget._bg.size=widget.size
        widget._line.rounded_rectangle=(widget.x,widget.y,widget.width,widget.height,radius)
    widget.bind(pos=upd,size=upd)

class ParticleField(Widget):
    def __init__(self,**kw):
        super().__init__(**kw); self.items=[]; self.enabled=True
        self.bind(size=self.reset,pos=self.reset); Clock.schedule_once(self.reset,0); Clock.schedule_interval(self.tick,1/30)
    def reset(self,*_):
        self.items=[[random.random()*max(1,self.width),random.random()*max(1,self.height),random.uniform(dp(1.5),dp(3.5)),random.uniform(-12,12),random.uniform(-18,18)] for _ in range(34)]; self.draw()
    def tick(self,dt):
        if not self.enabled:return
        for p in self.items:
            p[0]=(p[0]+p[3]*dt)%max(1,self.width); p[1]=(p[1]+p[4]*dt)%max(1,self.height)
        self.draw()
    def draw(self):
        self.canvas.clear()
        with self.canvas:
            Color(.04,.40,.95,.055); Ellipse(pos=(self.x-self.width*.4,self.y+self.height*.48),size=(self.width*1.1,self.width*1.1))
            Color(.03,.65,1,.035); Ellipse(pos=(self.right-self.width*.7,self.y-self.width*.35),size=(self.width*.85,self.width*.85))
            for x,y,r,vx,vy in self.items:
                Color(.20,.72,1,.32); Ellipse(pos=(self.x+x,self.y+y),size=(r*2,r*2))

class ZSwitch(ButtonBehavior,Widget):
    active=BooleanProperty(False); accent=ListProperty(BLUE)
    def __init__(self,**kw):
        super().__init__(**kw); self.size_hint=(None,None); self.size=(dp(48),dp(27)); self.bind(pos=self.draw,size=self.draw,active=self.draw,accent=self.draw); self.draw()
    def on_press(self): self.active=not self.active
    def draw(self,*_):
        self.canvas.clear()
        with self.canvas:
            Color(*(self.accent if self.active else (.20,.27,.37,1))); RoundedRectangle(pos=self.pos,size=self.size,radius=[dp(15)])
            Color(1,1,1,1); d=dp(21); cx=self.right-dp(13.5) if self.active else self.x+dp(13.5); Ellipse(pos=(cx-d/2,self.center_y-d/2),size=(d,d))

class OptionCard(BoxLayout):
    def __init__(self,title,subtitle,icon,value,callback,**kw):
        super().__init__(orientation='horizontal',spacing=dp(8),padding=[dp(9),dp(8)],size_hint_y=None,height=dp(77),**kw); card_canvas(self)
        ico=Label(text=icon,font_size=sp(19),bold=True,color=CYAN,size_hint_x=None,width=dp(32)); self.add_widget(ico)
        labels=BoxLayout(orientation='vertical',spacing=dp(1))
        labels.add_widget(Label(text=title,bold=True,font_size=sp(11),color=(.92,.96,1,1),halign='left',valign='middle',text_size=(None,None)))
        labels.add_widget(Label(text=subtitle,font_size=sp(8.5),color=(.53,.66,.80,1),halign='left',valign='top'))
        self.add_widget(labels); sw=ZSwitch(active=value); sw.bind(active=lambda _,v:callback(v)); self.add_widget(sw)

class ZXMApp(App):
    def build(self):
        self.title=APP_NAME; self.device=device_model(); self.path=os.path.join(self.user_data_dir,'panel_zxm_settings.json')
        self.data=self.load(); self.tab='AIM'; Window.clearcolor=BG
        root=FloatLayout(); self.particles=ParticleField(); root.add_widget(self.particles)
        self.main=BoxLayout(orientation='vertical',padding=[dp(13),dp(9),dp(13),dp(8)],spacing=dp(8)); root.add_widget(self.main)
        self.header(); self.tabs(); self.scroll=ScrollView(do_scroll_x=False,bar_width=dp(2),scroll_type=['bars','content'])
        self.content=BoxLayout(orientation='vertical',size_hint_y=None,spacing=dp(10),padding=[0,dp(2),0,dp(12)]); self.content.bind(minimum_height=self.content.setter('height'))
        self.scroll.add_widget(self.content); self.main.add_widget(self.scroll); self.footer(); self.render(); Window.bind(on_keyboard=self.key); return root
    def defaults(self): return {'theme':'Dark','language':'English','animations':True,'keep':False,'aim':{x[0]:False for x in OPTIONS_AIM},'misc':{x[0]:False for x in OPTIONS_MISC},'fov':100,'speed':100}
    def load(self):
        d=self.defaults()
        try:
            if os.path.exists(self.path):
                x=json.load(open(self.path,encoding='utf-8'))
                if isinstance(x,dict):
                    for k,v in x.items():
                        if k in ('aim','misc') and isinstance(v,dict):d[k].update(v)
                        elif k in d:d[k]=v
        except Exception:pass
        return d
    def save(self):
        os.makedirs(self.user_data_dir,exist_ok=True); tmp=self.path+'.tmp'
        with open(tmp,'w',encoding='utf-8') as f:json.dump(self.data,f,ensure_ascii=False,indent=2)
        os.replace(tmp,self.path)
    def tr(self,k):return TEXT.get(self.data.get('language','English'),TEXT['English']).get(k,k)
    def header(self):
        h=BoxLayout(size_hint_y=None,height=dp(60),spacing=dp(10))
        logo=Button(text='♛',font_size=sp(29),bold=True,color=(1,1,1,1),size_hint_x=None,width=dp(52),background_normal='',background_color=BLUE); h.add_widget(logo)
        titles=BoxLayout(orientation='vertical',spacing=0)
        titles.add_widget(Label(text='PANEL ZXM',bold=True,font_size=sp(19),color=(.92,.97,1,1),halign='left'))
        titles.add_widget(Label(text='P R E M I U M  •  GAMING PANEL',font_size=sp(8),color=CYAN,halign='left'))
        h.add_widget(titles)
        self.status=Label(text='● READY',bold=True,font_size=sp(8),color=CYAN,size_hint_x=None,width=dp(62)); h.add_widget(self.status); self.main.add_widget(h)
        device=BoxLayout(size_hint_y=None,height=dp(91),padding=dp(11),spacing=dp(10)); card_canvas(device,color=(.035,.10,.19,.98),outline=(.05,.48,.85,.55))
        pic=Label(text='▣',font_size=sp(39),color=CYAN,size_hint_x=None,width=dp(60)); device.add_widget(pic)
        info=BoxLayout(orientation='vertical',spacing=dp(3)); info.add_widget(Label(text='DEVICE MODEL',font_size=sp(8),bold=True,color=CYAN,halign='left'))
        info.add_widget(Label(text=self.device,font_size=sp(12),bold=True,color=(.94,.97,1,1),halign='left',shorten=True))
        info.add_widget(Label(text='ANDROID  •  DEVICE PROFILE',font_size=sp(8),color=(.56,.68,.81,1),halign='left')); device.add_widget(info); self.main.add_widget(device)
    def tabs(self):
        self.tabbar=BoxLayout(size_hint_y=None,height=dp(43),spacing=dp(5),padding=dp(3)); card_canvas(self.tabbar,color=(.025,.055,.10,.96),outline=(.08,.22,.38,.7)); self.buttons={}
        for name in ('AIM','MISC','SETTINGS'):
            b=Button(text=name,bold=True,font_size=sp(10),background_normal='',background_color=(0,0,0,0),color=(.62,.73,.85,1)); b.bind(on_release=lambda _,n=name:self.choose(n)); self.tabbar.add_widget(b); self.buttons[name]=b
        self.main.add_widget(self.tabbar)
    def footer(self):
        f=BoxLayout(size_hint_y=None,height=dp(57),spacing=dp(8),padding=[dp(2),dp(3)])
        notice=BoxLayout(orientation='vertical',spacing=0); notice.add_widget(Label(text='FOR PANEL PURCHASE',bold=True,font_size=sp(8),color=(1,.30,.39,1),halign='left'))
        notice.add_widget(Label(text='Telegram: @MMD_FFG',bold=True,font_size=sp(10),color=(1,.52,.57,1),halign='left')); f.add_widget(notice)
        b=Button(text=self.tr('save'),bold=True,font_size=sp(10),color=(1,1,1,1),size_hint_x=None,width=dp(142),background_normal='',background_color=BLUE); b.bind(on_release=lambda *_:self.save_toast()); f.add_widget(b); self.main.add_widget(f)
    def choose(self,n):self.tab=n; self.render()
    def render(self):
        for n,b in self.buttons.items():b.background_color=BLUE if n==self.tab else (0,0,0,0); b.color=(1,1,1,1) if n==self.tab else (.62,.73,.85,1)
        self.content.clear_widgets()
        if self.tab=='SETTINGS':self.settings_page()
        else:self.feature_page(self.tab)
    def heading(self,title,sub=''):
        box=BoxLayout(orientation='vertical',size_hint_y=None,height=dp(42),spacing=0)
        box.add_widget(Label(text=title,bold=True,font_size=sp(14),color=(.91,.96,1,1),halign='left'))
        if sub:box.add_widget(Label(text=sub,font_size=sp(8.5),color=(.49,.66,.82,1),halign='left'))
        self.content.add_widget(box)
    def feature_page(self,tab):
        key='aim' if tab=='AIM' else 'misc'; opts=OPTIONS_AIM if key=='aim' else OPTIONS_MISC
        active=sum(bool(self.data[key].get(o[0])) for o in opts)
        hero=BoxLayout(orientation='vertical',size_hint_y=None,height=dp(116),padding=[dp(14),dp(9)],spacing=dp(2)); card_canvas(hero,color=(.025,.13,.25,.98),outline=(.05,.52,.95,.7))
        hero.add_widget(Label(text='◎  '+('AIM SETTINGS' if key=='aim' else 'MISC FEATURES'),font_size=sp(15),bold=True,color=(.96,.98,1,1),halign='left'))
        hero.add_widget(Label(text='Optimize your setup and preferences' if key=='aim' else 'Customize your panel experience',font_size=sp(9),color=(.61,.78,.92,1),halign='left'))
        hero.add_widget(Label(text=f'{active} / {len(opts)} OPTIONS ENABLED',font_size=sp(9),bold=True,color=CYAN,halign='left')); self.content.add_widget(hero)
        self.heading('AIM CONTROLS' if key=='aim' else 'MISC CONTROLS','These switches save local preferences only')
        grid=GridLayout(cols=2,spacing=dp(8),size_hint_y=None); grid.bind(minimum_height=grid.setter('height'))
        for name,sub,ico in opts:
            grid.add_widget(OptionCard(name,sub,ico,bool(self.data[key].get(name)),lambda v,n=name,k=key:self.set_option(k,n,v)))
        self.content.add_widget(grid)
        if key=='aim':
            self.heading('SENSITIVITY PREVIEW','Local slider values — not injected into the game')
            self.slider_row('Aim FOV','fov'); self.slider_row('Aim Speed','speed')
    def slider_row(self,title,key):
        box=BoxLayout(orientation='vertical',size_hint_y=None,height=dp(66),padding=[dp(10),dp(5)],spacing=0); card_canvas(box)
        line=BoxLayout(size_hint_y=None,height=dp(23)); line.add_widget(Label(text=title,font_size=sp(10),bold=True,color=(.91,.96,1,1),halign='left')); val=Label(text=str(self.data[key])+'%',font_size=sp(10),color=CYAN,size_hint_x=None,width=dp(48)); line.add_widget(val); box.add_widget(line)
        s=Slider(min=0,max=200,value=self.data[key],step=1); s.bind(value=lambda _,v,k=key,l=val:(self.data.__setitem__(k,int(v)),setattr(l,'text',str(int(v))+'%'))); box.add_widget(s); self.content.add_widget(box)
    def settings_page(self):
        self.heading(self.tr('device'),'Detected from Android when available')
        d=BoxLayout(orientation='vertical',size_hint_y=None,height=dp(65),padding=dp(10)); card_canvas(d); d.add_widget(Label(text=self.device,bold=True,font_size=sp(12),color=(.94,.97,1,1),halign='left')); d.add_widget(Label(text='Device model',font_size=sp(9),color=(.52,.68,.82,1),halign='left')); self.content.add_widget(d)
        self.heading(self.tr('theme'))
        row=BoxLayout(size_hint_y=None,height=dp(43),spacing=dp(5))
        for v in ('Dark','Light','System'):
            b=Button(text=v,font_size=sp(10),background_normal='',background_color=BLUE if self.data['theme']==v else PANEL,color=(1,1,1,1)); b.bind(on_release=lambda _,x=v:self.set_setting('theme',x)); row.add_widget(b)
        self.content.add_widget(row)
        for title,key in ((self.tr('animations'),'animations'),(self.tr('keep'),'keep')):
            r=BoxLayout(size_hint_y=None,height=dp(56),padding=dp(10)); card_canvas(r); r.add_widget(Label(text=title,font_size=sp(10),color=(.9,.95,1,1),halign='left')); sw=ZSwitch(active=bool(self.data[key])); sw.bind(active=lambda _,v,k=key:self.set_setting(k,v)); r.add_widget(sw); self.content.add_widget(r)
        self.heading(self.tr('language'))
        row=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(5))
        for v in ('English','فارسی'):
            b=Button(text=v,background_normal='',background_color=BLUE if self.data['language']==v else PANEL,color=(1,1,1,1)); b.bind(on_release=lambda _,x=v:self.set_setting('language',x)); row.add_widget(b)
        self.content.add_widget(row)
        reset=Button(text=self.tr('reset'),size_hint_y=None,height=dp(42),background_normal='',background_color=(.55,.10,.17,1),color=(1,1,1,1)); reset.bind(on_release=self.reset); self.content.add_widget(reset)
    def set_option(self,k,n,v):self.data[k][n]=bool(v); self.save(); self.render()
    def set_setting(self,k,v):
        self.data[k]=v
        if k=='animations':self.particles.enabled=bool(v)
        if k=='keep':self.keep_screen(bool(v))
        self.save(); self.render()
    def keep_screen(self,on):
        try:
            from jnius import autoclass
            a=autoclass('org.kivy.android.PythonActivity').mActivity; w=autoclass('android.view.WindowManager$LayoutParams')
            (a.getWindow().addFlags if on else a.getWindow().clearFlags)(w.FLAG_KEEP_SCREEN_ON)
        except Exception:pass
    def reset(self,*_):self.data=self.defaults(); self.save(); self.render(); self.toast(self.tr('reset_done'))
    def save_toast(self,*_):
        for k in ('fov','speed'):self.data[k]=int(self.data[k])
        self.save(); self.toast(self.tr('saved'))
    def toast(self,msg):
        t=Label(text=msg,size_hint=(None,None),size=(dp(245),dp(38)),pos_hint={'center_x':.5,'y':.11},bold=True,color=(1,1,1,1),font_size=sp(10)); card_canvas(t,color=(.04,.18,.31,.98)); self.root.add_widget(t); Animation(opacity=0,duration=1.5).start(t); Clock.schedule_once(lambda _:self.root.remove_widget(t) if t.parent else None,1.8)
    def key(self,window,key,*_):
        if key==27 and self.tab!='AIM':self.choose('AIM'); return True
        return False
    def on_pause(self):self.save(); return True
    def on_stop(self):self.save()

if __name__=='__main__': ZXMApp().run()
