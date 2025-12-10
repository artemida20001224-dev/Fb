import os
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.properties import NumericProperty, ListProperty
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, Ellipse
from random import randint
from kivy.core.window import Window
from kivy.uix.image import Image

Window.fullscreen = True
HIGHSCORE_FILE = "highscore.txt"

# --------------------- Highscore ---------------------
def load_highscore():
    if os.path.exists(HIGHSCORE_FILE):
        try:
            return int(open(HIGHSCORE_FILE).read())
        except:
            return 0
    return 0

def save_highscore(score):
    try:
        open(HIGHSCORE_FILE, "w").write(str(score))
    except:
        pass

# --------------------- PLAYER ---------------------
class Player(Widget):
    velocity_y = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size = (60, 60)
        img_path = "2.png"
        self._use_image = False
        if os.path.exists(img_path):
            try:
                self.sprite = Image(source=img_path, allow_stretch=True, keep_ratio=False)
                self.sprite.size = self.size
                self.add_widget(self.sprite)
                self._use_image = True
            except:
                self._use_image = False
        if not self._use_image:
            with self.canvas:
                Color(0, 1, 0)
                self._ellipse = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=self.update_visual, size=self.update_visual)

    def update_visual(self, *args):
        if self._use_image:
            self.sprite.pos = self.pos
            self.sprite.size = self.size
        else:
            self._ellipse.pos = self.pos
            self._ellipse.size = self.size

    def move(self, parent_height, paused=False):
        if paused:
            return
        if self.center_y > parent_height / 2:
            self.velocity_y -= 0.5
        else:
            self.velocity_y += 0.5
        self.y += self.velocity_y
        if self.y < 0:
            self.y = 0
            self.velocity_y = 0
        if self.top > parent_height:
            self.top = parent_height
            self.velocity_y = 0

# --------------------- OBSTACLE ---------------------
class Obstacle(Widget):
    def __init__(self, color=(1,0,0), image_path=None, **kwargs):
        super().__init__(**kwargs)
        self.size = kwargs.get('size', (40,20))
        self._use_image = False
        self._image_widget = None
        self._rect = None

        if image_path and os.path.exists(image_path):
            try:
                self._image_widget = Image(source=image_path, allow_stretch=True, keep_ratio=False)
                self._image_widget.size = self.size
                self.add_widget(self._image_widget)
                self._use_image = True
            except:
                self._use_image = False

        if not self._use_image:
            with self.canvas:
                Color(*color)
                self._rect = Rectangle(pos=self.pos, size=self.size)

        self.bind(pos=self.update_visual, size=self.update_visual)

    def update_visual(self, *args):
        if self._use_image and self._image_widget:
            self._image_widget.pos = self.pos
            self._image_widget.size = self.size
        elif self._rect:
            self._rect.pos = self.pos
            self._rect.size = self.size

# --------------------- BONUS ---------------------
class Bonus(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size = kwargs.get("size", (20,20))
        img_path = "bonus.png"
        self._use_image = False
        if os.path.exists(img_path):
            try:
                self.sprite = Image(source=img_path, allow_stretch=True, keep_ratio=False)
                self.sprite.size = self.size
                self.add_widget(self.sprite)
                self._use_image = True
            except:
                self._use_image = False
        if not self._use_image:
            with self.canvas:
                Color(1,1,0)
                self.ellipse = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=self.update_visual, size=self.update_visual)

    def update_visual(self, *args):
        if self._use_image:
            self.sprite.pos = self.pos
            self.sprite.size = self.size
        else:
            self.ellipse.pos = self.pos
            self.ellipse.size = self.size

# --------------------- GAME SCREEN ---------------------
class GameScreen(Screen):
    player = None
    obstacles_top = ListProperty([])
    obstacles_bottom = ListProperty([])
    bonuses = ListProperty([])
    score = NumericProperty(0)
    highscore = NumericProperty(load_highscore())
    paused = False
    speed_multiplier = NumericProperty(1.0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game_area = Widget()
        self.add_widget(self.game_area)

        # ----------------- ФОН (цикличный) -----------------
        # пути к файлам (твои)
        self.bg_top_path = "wer.png"    # верхняя картинка
        self.bg_bottom_path = "nis.png" # нижняя картинка

        # скорости пикселей/сек
        self.bg_speed_top = 185
        self.bg_speed_bottom = 185

        # контейнеры для 2 тайлов каждого фона
        self.bg_top_imgs = [None, None]      # либо Image, либо Rectangle
        self.bg_bottom_imgs = [None, None]

        # индикаторы типа: 'img' или 'rect'
        self.bg_top_type = None
        self.bg_bottom_type = None

        # создаём тайлы фонов (добавляем в game_area до остальных виджетов, чтобы фон был позади)
        if os.path.exists(self.bg_top_path):
            self.bg_top_type = 'img'
            self.bg_top_imgs[0] = Image(source=self.bg_top_path, allow_stretch=True, keep_ratio=False)
            self.bg_top_imgs[1] = Image(source=self.bg_top_path, allow_stretch=True, keep_ratio=False)
            # добавляем сначала, чтобы быть внизу
            self.game_area.add_widget(self.bg_top_imgs[0])
            self.game_area.add_widget(self.bg_top_imgs[1])
        else:
            self.bg_top_type = 'rect'
            with self.game_area.canvas.before:
                Color(0,0,0)
                self.bg_top_imgs[0] = Rectangle()
                self.bg_top_imgs[1] = Rectangle()

        if os.path.exists(self.bg_bottom_path):
            self.bg_bottom_type = 'img'
            self.bg_bottom_imgs[0] = Image(source=self.bg_bottom_path, allow_stretch=True, keep_ratio=False)
            self.bg_bottom_imgs[1] = Image(source=self.bg_bottom_path, allow_stretch=True, keep_ratio=False)
            self.game_area.add_widget(self.bg_bottom_imgs[0])
            self.game_area.add_widget(self.bg_bottom_imgs[1])
        else:
            self.bg_bottom_type = 'rect'
            with self.game_area.canvas.before:
                Color(1,1,1)
                self.bg_bottom_imgs[0] = Rectangle()
                self.bg_bottom_imgs[1] = Rectangle()

        # bind & init
        Window.bind(on_resize=self._on_window_resize)
        self.game_area.bind(size=self.update_bg, pos=self.update_bg)
        Clock.schedule_once(lambda dt: self.update_bg(), 0)

        # ----------------- Игрок -----------------
        self.player = Player()
        self.game_area.add_widget(self.player)

        # ----------------- Верхняя панель -----------------
        self.top_panel = BoxLayout(orientation='horizontal', size_hint=(None,None), height=50, spacing=12, padding=8)
        self.top_panel.width = 650
        self.top_panel.pos = (10, self.height-70)

        self.pause_button = Button(text="Пауза", size_hint=(None,None), size=(150,50))
        self.pause_button.bind(on_release=self.toggle_pause)
        self.top_panel.add_widget(self.pause_button)

        self.score_label = Label(text=f"Счёт: {self.score}", font_size=28, size_hint=(None,None), size=(200,50))
        self.highscore_label = Label(text=f"Рекорд: {self.highscore}", font_size=28, size_hint=(None,None), size=(200,50))
        self.top_panel.add_widget(self.score_label)
        self.top_panel.add_widget(self.highscore_label)
        self.add_widget(self.top_panel)

        self.bind(size=self.on_size)
        Clock.schedule_once(lambda dt: self.start_game_loops(), 0.1)

    def _on_window_resize(self, inst, w, h):
        self.update_bg()

    def update_bg(self, *args):
        # выставляем размеры и начальные позиции для тайлов
        w = self.width or Window.width
        h = self.height or Window.height
        half = h / 2

        # Верх: два тайла — первый на 0, второй справа от первого
        for i in (0,1):
            if self.bg_top_type == 'img':
                img = self.bg_top_imgs[i]
                img.size = (w, half)
                img.y = half
                img.x = 0 if i == 0 else w
            else:  # rect
                rect = self.bg_top_imgs[i]
                rect.size = (w, half)
                rect.pos = (0, half) if i == 0 else (w, half)

        # Низ: два тайла — первый на 0, второй слева от первого (чтобы двигался вправо)
        for i in (0,1):
            if self.bg_bottom_type == 'img':
                img = self.bg_bottom_imgs[i]
                img.size = (w, half)
                img.y = 0
                img.x = 0 if i == 0 else -w
            else:
                rect = self.bg_bottom_imgs[i]
                rect.size = (w, half)
                rect.pos = (0, 0) if i == 0 else (-w, 0)

    # ----------------- Игровой цикл -----------------
    def start_game_loops(self):
        self.speed_multiplier = 1.0
        # unschedule previous
        for ev in ['ev_upd','ev_obs','ev_bonus','ev_score','ev_speed','ev_bg']:
            if hasattr(self,ev):
                try:
                    Clock.unschedule(getattr(self,ev))
                except: pass
        # schedule loops
        self.ev_upd = Clock.schedule_interval(self.update, 1/60.0)
        self.ev_obs = Clock.schedule_interval(self.add_obstacles, 1.5)
        self.ev_bonus = Clock.schedule_interval(self.add_bonus, 3.0)
        self.ev_score = Clock.schedule_interval(self.increment_score, 0.25)
        self.ev_speed = Clock.schedule_interval(self.increase_speed, 5.0)
        # background movement
        self.ev_bg = Clock.schedule_interval(self.move_bg, 1/60.0)

    def stop_game_loops(self):
        for ev in ['ev_upd','ev_obs','ev_bonus','ev_score','ev_speed','ev_bg']:
            if hasattr(self,ev):
                try:
                    Clock.unschedule(getattr(self,ev))
                except: pass

    def increase_speed(self, dt):
        self.speed_multiplier += 0.1

    def on_size(self, *args):
        if not (self.width and self.height):
            return
        self.player.pos = (self.width/2 - self.player.width/2, self.height/2)
        self.top_panel.pos = (10, self.height-70)
        self.update_bg()

    def increment_score(self, dt):
        if not self.paused:
            self.score += 1
            self.score_label.text = f"Счёт: {self.score}"
            self.highscore_label.text = f"Рекорд: {self.highscore}"

    def toggle_pause(self, instance):
        self.paused = not self.paused
        self.pause_button.text = "Продолжить" if self.paused else "Пауза"
        if self.paused:
            self.stop_game_loops()
        else:
            self.start_game_loops()

    def on_touch_down(self, touch):
        if self.pause_button.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        if self.paused:
            return
        self.player.velocity_y = 10 if self.player.center_y > self.height/2 else -10

    def update(self, dt):
        if self.paused: return
        self.player.move(self.height)

        for obs in list(self.obstacles_top):
            obs.x -= 4 * self.speed_multiplier
            if obs.right < 0:
                try: self.game_area.remove_widget(obs)
                except: pass
                try: self.obstacles_top.remove(obs)
                except: pass
            elif obs.collide_widget(self.player):
                self.go_to_menu()
                return

        for obs in list(self.obstacles_bottom):
            obs.x += 4 * self.speed_multiplier
            if obs.x > self.width:
                try: self.game_area.remove_widget(obs)
                except: pass
                try: self.obstacles_bottom.remove(obs)
                except: pass
            elif obs.collide_widget(self.player):
                self.go_to_menu()
                return

        for b in list(self.bonuses):
            b.x += (-4 if b.center_y > self.height/2 else 4) * self.speed_multiplier
            if (b.right < 0) or (b.x > self.width):
                try: self.game_area.remove_widget(b)
                except: pass
                try: self.bonuses.remove(b)
                except: pass
                continue
            if b.collide_widget(self.player):
                self.score += 5
                try: self.game_area.remove_widget(b)
                except: pass
                try: self.bonuses.remove(b)
                except: pass

    # ---------- Фон: движение (верх влево, низ вправо) ----------
    def move_bg(self, dt):
        if self.paused:
            return

        w = self.width or Window.width
        # Верх: двигаем влево
        for i in (0,1):
            if self.bg_top_type == 'img':
                img = self.bg_top_imgs[i]
                img.x -= self.bg_speed_top * dt
            else:
                rect = self.bg_top_imgs[i]
                x, y = rect.pos
                rect.pos = (x - self.bg_speed_top * dt, y)

        # если вышел за предел, перемещаем справа
        # получаем текущ x двух тайлов
        def _get_x_top(i):
            if self.bg_top_type == 'img':
                return self.bg_top_imgs[i].x
            else:
                return self.bg_top_imgs[i].pos[0]
        x0 = _get_x_top(0)
        x1 = _get_x_top(1)
        if x0 <= -w:
            # переместить 0 вправо от 1
            if self.bg_top_type == 'img':
                self.bg_top_imgs[0].x = x1 + w
            else:
                _, y = self.bg_top_imgs[0].pos
                self.bg_top_imgs[0].pos = (x1 + w, y)
        if x1 <= -w:
            if self.bg_top_type == 'img':
                self.bg_top_imgs[1].x = x0 + w
            else:
                _, y = self.bg_top_imgs[1].pos
                self.bg_top_imgs[1].pos = (x0 + w, y)

        # Низ: двигаем вправо
        for i in (0,1):
            if self.bg_bottom_type == 'img':
                img = self.bg_bottom_imgs[i]
                img.x += self.bg_speed_bottom * dt
            else:
                rect = self.bg_bottom_imgs[i]
                x, y = rect.pos
                rect.pos = (x + self.bg_speed_bottom * dt, y)

        # проверяем выход за правый край
        def _get_x_bot(i):
            if self.bg_bottom_type == 'img':
                return self.bg_bottom_imgs[i].x
            else:
                return self.bg_bottom_imgs[i].pos[0]
        bx0 = _get_x_bot(0)
        bx1 = _get_x_bot(1)
        if bx0 >= w:
            # переместить 0 влево от 1
            if self.bg_bottom_type == 'img':
                self.bg_bottom_imgs[0].x = bx1 - w
            else:
                _, y = self.bg_bottom_imgs[0].pos
                self.bg_bottom_imgs[0].pos = (bx1 - w, y)
        if bx1 >= w:
            if self.bg_bottom_type == 'img':
                self.bg_bottom_imgs[1].x = bx0 - w
            else:
                _, y = self.bg_bottom_imgs[1].pos
                self.bg_bottom_imgs[1].pos = (bx0 - w, y)

    # ------------------- Платформы -------------------
    def add_obstacles(self, dt):
        if self.paused: return

        top_img = "nestavit budet bag.png"
        bottom_img = "nestavit.png"

        # Верхняя
        y_top = randint(int(self.height/2)+40, max(int(self.height)-60, int(self.height/2)+41))
        obs_top = Obstacle(
            image_path=top_img if os.path.exists(top_img) else None,
            color=(1,1,1),
            pos=(self.width, y_top),
            size=(40,20)
        )
        self.game_area.add_widget(obs_top)
        self.obstacles_top.append(obs_top)

        # Нижняя
        y_bottom = randint(80, max(int(self.height/2)-80, 81))
        obs_bottom = Obstacle(
            image_path=bottom_img if os.path.exists(bottom_img) else None,
            color=(0,0,0),
            pos=(-80, y_bottom),
            size=(40,20)
        )
        self.game_area.add_widget(obs_bottom)
        self.obstacles_bottom.append(obs_bottom)

    # ------------------- Бонусы -------------------
    def add_bonus(self, dt):
        if self.paused: return
        margin = 20
        low = margin
        high = max(margin,int(self.height)-margin)
        y_pos = randint(low, high)
        tries = 0
        while tries < 30:
            safe = True
            bonus_h = 20
            for obs in self.obstacles_top+self.obstacles_bottom:
                if (y_pos+bonus_h>obs.y) and (y_pos<obs.top):
                    safe=False
                    break
            if safe: break
            y_pos = randint(low, high)
            tries += 1
        x_pos = self.width if y_pos>self.height/2 else 0
        bonus = Bonus(pos=(x_pos, y_pos), size=(20,20))
        self.game_area.add_widget(bonus)
        self.bonuses.append(bonus)

    def clear_game_area(self):
        # Удаляем только платформы и бонусы, фон остаётся
        for obj in list(self.obstacles_top+self.obstacles_bottom+self.bonuses):
            try: self.game_area.remove_widget(obj)
            except: pass
        self.obstacles_top=[]
        self.obstacles_bottom=[]
        self.bonuses=[]

    def go_to_menu(self):
        try:
            self.highscore = max(self.highscore, self.score)
            save_highscore(self.highscore)
        except: pass
        self.score = 0
        self.clear_game_area()
        self.stop_game_loops()
        self.manager.current='menu'

# --------------------- MENU ---------------------
class MenuScreen(Screen):
    def __init__(self,**kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', spacing=20, padding=80)
        btn_play = Button(text="Играть", font_size=36)
        btn_reset = Button(text="Сбросить рекорд", font_size=36)
        btn_exit = Button(text="Выход", font_size=36)
        btn_play.bind(on_release=self.play_game)
        btn_reset.bind(on_release=self.reset_highscore)
        btn_exit.bind(on_release=self.exit_game)
        layout.add_widget(btn_play)
        layout.add_widget(btn_reset)
        layout.add_widget(btn_exit)
        self.add_widget(layout)

    def play_game(self, instance):
        self.manager.current='game'
        game = self.manager.get_screen('game')
        game.clear_game_area()
        game.score = 0
        if game.width and game.height:
            game.player.pos = (game.width/2 - game.player.width/2, game.height/2)
        else:
            game.player.pos = (100,100)
        game.player.velocity_y=0
        game.paused=False
        game.start_game_loops()

    def reset_highscore(self, instance):
        from kivy.uix.popup import Popup
        content = BoxLayout(orientation='vertical', spacing=20, padding=20)
        lbl = Label(text="вы точно хотите сбросить рекорд?", font_size=28)
        buttons = BoxLayout(spacing=20)
        btn_yes = Button(text="Да")
        btn_no = Button(text="Нет")
        buttons.add_widget(btn_yes)
        buttons.add_widget(btn_no)
        content.add_widget(lbl)
        content.add_widget(buttons)
        popup = Popup(title="Сброс рекорда", content=content, size_hint=(0.8,0.4))
        btn_yes.bind(on_release=lambda x:self.confirm_reset(popup))
        btn_no.bind(on_release=popup.dismiss)
        popup.open()

    def confirm_reset(self,popup):
        self.manager.get_screen('game').highscore = 0
        save_highscore(0)
        popup.dismiss()

    def exit_game(self, instance):
        App.get_running_app().stop()

# --------------------- APP ---------------------
class MirrorWingsApp(App):
    def build(self):
        sm = ScreenManager(transition=FadeTransition())
        sm.add_widget(MenuScreen(name='menu'))
        sm.add_widget(GameScreen(name='game'))
        sm.current='menu'
        return sm

if __name__=='__main__':
    MirrorWingsApp().run()