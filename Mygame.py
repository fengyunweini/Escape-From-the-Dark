import arcade as aa
import _locale
import sys
import os
import configparser

# 资源
base_dir = os.path.dirname(os.path.realpath(sys.argv[0]))
os.chdir(base_dir)

_locale._getdefaultlocale = (lambda *args: ['en_US', 'utf8'])

# 配置文件
config = configparser.ConfigParser() # 实例化
config.read("config.ini")

# 放大系数
map_scale = float(config["GameSettings"]["map_scale"])

# 地图
path = "maps/"
level = [] # self.level
level_path = [] # self.level对应的map_path
x = 0
for filename in os.listdir(path): # 读取
    a = os.path.join(path,filename)
    b = a[5:10] # 获取所有按格式命名的文件，格式为level{关卡数}.tmx，包含level0
    d = a[::-1][:4][::-1] # 获取文件后缀
    if b == "level" and d == ".tmx":
        c = os.path.join(path,filename)[10:-4] # 获得关卡数
        out_path = f"{path}level{c}" # 输出整合后文件路径
        level_path.append(out_path)
        level.append(x)
        x += 1
level_path.sort()
level_dict = dict(zip(level,level_path))
levels = len(level_path) # 地图数量（含level0）

# 玩家速度
player_move_speed = int(config["PlayerSettings"]["player_speed"])
player_jump_speed = int(config["PlayerSettings"]["player_jump_speed"])

# 重力
gravity = float(config["GameSettings"]["gravity"])

# 游戏状态
game_status_image = {    
    "INGAME":"NONE",
    "WIN":"images/clear_stage.png",
    "LOST":"NONE",
    "WINNER":"images/winner.png",
    # "PAUSED":"images/winner.png"
    # "START":"images/start.png" # 已失效
}

# 游戏关卡
start_level = int(config["GameSettings"]["start_level"])
max_level = levels-1

# 窗口
screen_width = int(30 * 64 * map_scale)
screen_height = int(20 * 64 * map_scale)
screen_title = str(config["BasicSettings"]["game_title"])
screen_color = config["BasicSettings"]["screen_color"]
exec(f"screen_color = aa.color.{screen_color}") # 设置背景颜色

class Button: # 按钮方法
    def __init__(self, x, y, width, height, text, color, action):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.text = text
        self.color = color
        self.action = action  # 按钮点击时的回调函数

    def draw(self):
        # 绘制按钮
        aa.draw_rectangle_filled(self.x, self.y, self.width, self.height, self.color)
        aa.draw_text(self.text, self.x - len(self.text) * 5, self.y - 10, aa.color.WHITE, 18)

    def is_clicked(self, x, y):
        # 判断按钮是否被点击
        return self.x - self.width / 2 < x < self.x + self.width / 2 and \
               self.y - self.height / 2 < y < self.y + self.height / 2

class MyGame(aa.Window):
    def __init__(self):
        super().__init__(screen_width, screen_height, screen_title)
        self.background_color = screen_color
        self.level = start_level
        # 字体
        self.font = aa.load_font("font/Kenney_Future.ttf")
        
        # 暂停界面
        self.paused_layer = aa.SpriteList()
        self.paused_text = aa.Sprite(center_x=screen_width//2,center_y=screen_height//2)
        self.paused_text.text = "1111"
        self.paused_text.text_color = aa.color.WHITE
        self.paused_text.font_size = 20
        self.paused_layer.append(self.paused_text)
        # is_settings_menu_status = False
        self.in_settings_menu = ""
        
        # 菜单按钮
        self.resume_button = Button(screen_width / 2, screen_height / 2 - 25, 200, 50, "继续游戏", (71,30,28), self.nopaused)
        self.restart_button = Button(screen_width / 2, screen_height / 2 - 75, 200, 50, "重新开始", (71,30,28), self.setup)
        self.settings_button = Button(screen_width / 2, screen_height / 2 - 125, 200, 50, "游戏设置", (71,30,28), self.draw_settings_menu)
        self.exit_button = Button(screen_width / 2, screen_height / 2 - 175, 200, 50, "退出游戏", (71,30,28), self.exitgame)

        self.save_game_button = Button(screen_width / 2, screen_height / 2 - 25, 200, 50, "保存进度", (128,0,32), self.save_game)
        self.default_save_game = Button(screen_width / 2, screen_height / 2 - 75, 200, 50, "删除进度", (128,0,32), self.resetup_save_game)
        self.sounds_button = Button(screen_width / 2, screen_height / 2 - 125, 200, 50, "开关声音", (128,0,32), self.back_to_pause_menu)
        self.main_menu_button = Button(screen_width / 2, screen_height / 2 - 175, 200, 50, "主菜单", (128,0,32), self.back_to_pause_menu)

    def setup(self):
        # 游戏暂停
        self.paused = False
        self.can_paused = True
        # 加载地图
        map_name = f"{level_dict.get(self.level)}.tmx"
        self.tile_map = aa.load_tilemap(map_name, scaling=map_scale) # 加载地图
        self.scene = aa.Scene.from_tilemap(self.tile_map) # 加载画面
        # 转换属性
        for brick in self.scene.name_mapping["砖块"]: # 访问砖块图层
            brick.properties["num"] = int(brick.properties["num"])
        # 玩家
        self.player = self.scene.name_mapping["玩家"][0]
        # 物理引擎
        static = [self.scene.name_mapping["墙"],self.scene.name_mapping["砖块"]]
        platforms = []
        if self.scene.name_mapping.get("移动的砖块"):
            platforms.append(self.scene.name_mapping["移动的砖块"])
        if self.scene.name_mapping.get("弹簧"):
            platforms.append(self.scene.name_mapping["弹簧"])
        self.physics_engine = aa.PhysicsEnginePlatformer(self.player,walls=static,gravity_constant=gravity,platforms=platforms)
        # 上一次是否在砖块上
        self.pre_is_on_brick = self.is_on_brick()
        # 数字为0的砖块
        self.zero_brick_list = aa.SpriteList()
        # 游戏状态
        self.game_status = aa.Sprite() # 创建精灵
        self.game_status.position = screen_width // 2 , screen_height // 2 # 加载在窗口中心
        self.game_status.scale = map_scale # 缩放系数
        self.game_status.text = "INGAME" # 设置初始状态为游戏中
        # 相机
        self.player_camera = aa.Camera(screen_width,screen_height)
        # 游戏状态相机
        self.game_status_camera = aa.Camera(screen_width,screen_height)
        # 多段跳
        if config["ExtendedSettings"]["multi_jump_mode"] == "True":
            self.physics_engine.enable_multi_jump(int(config["ExtendedSettings"]["multi_jump_count"]))
        # 开始界面
        if self.level == 0:
            # self.game_status.text = "START" # 无需使用加载界面，WIN状态即可实现进入下一关
            # self.game_status.texture = aa.load_texture(game_status_image[self.game_status.text]) # 加载界面被内置在地图中，代码作废
            self.game_status.text = "WIN"
        # 关卡
        info = f"关卡{self.level}"
        if config["ExtendedSettings"]["level_count_mode"] == "True" and self.level != 0: # 如果关卡显示未被关闭且不处于第0关
            level_count_color = f'aa.color.{config["ExtendedSettings"]["level_count_color"]}'
            exec(f'self.level_name = aa.Text(info,screen_width // 2,screen_height-20,{level_count_color},font_size=15,anchor_x="center",anchor_y="center",font_name=self.font)')
        if self.level == 0:
            self.level_name = aa.Text("",0,0)

    def on_draw(self):
        aa.start_render()
        if self.paused: # 暂停
            if self.tile_map.width * self.tile_map.tile_width * map_scale > screen_width:
                self.player_camera.use()
            self.scene.draw() # 绘制画面
            self.draw_brick_num()
            self.game_status_camera.use()
            self.level_name.draw()
            self.game_status.draw()
            if self.can_paused:
                # if self.is_settings_menu_status == False:
                if self.in_settings_menu != True:
                    self.draw_pause_menu()
                elif self.in_settings_menu == True:
                    self.draw_settings_menu()
            
        else: # 正常游戏
            if self.tile_map.width * self.tile_map.tile_width * map_scale > screen_width:
                self.player_camera.use()
            self.scene.draw() # 绘制画面
            self.draw_brick_num()
            self.game_status_camera.use()
            self.level_name.draw()
            self.game_status.draw()

    def nopaused(self): # 解除暂停
        self.paused = False

    def back_to_pause_menu(self):
        self.in_settings_menu = False

    def save_game(self):
        config["GameSettings"]["start_level"] = str(self.level)
        with open("config.ini","w") as configfile:
            config.write(configfile)

    def resetup_save_game(self):
        config["GameSettings"]["start_level"] = "0"
        with open("config.ini","w") as configfile:
            config.write(configfile)

    # def is_settings_menu(self):
    #     self.is_settings_menu_status = True

    def exitgame(self):
        self.close()

    def on_update(self,time):
        if self.paused: # 暂停状态不刷新
            return
        self.player.update()
        self.physics_engine.update()
        self.deal_jump()
        if self.game_status.text == "INGAME": # 只有游戏进行中才能侦测游戏状态 // 保证游戏结束不会继续执行判断语句
            self.deal_game_status()
        self.move_player_camera()

    # 按下按键
    def on_key_press(self,key,modifires):
        if key == aa.key.SPACE and self.physics_engine.can_jump():
            self.physics_engine.jump(player_jump_speed) # 上
        if key == aa.key.LCTRL:
            self.player.change_y = -player_move_speed # 下
        if key == aa.key.W and self.physics_engine.can_jump():
            self.physics_engine.jump(player_jump_speed) # 上
        if key == aa.key.S:
            self.player.change_y = -player_move_speed # 下
        if key == aa.key.D:
            self.player.change_x = player_move_speed # 右
        if key == aa.key.A:
            self.player.change_x = -player_move_speed # 左
        if key == aa.key.R:
            self.setup()
        if key == aa.key.ENTER: # 回车进入下一关
            if config["BasicSettings"]["debug_mode"] == "True":
                if self.level < max_level:
                    self.level += 1
                    self.setup()
            elif self.game_status.text == "WIN":
                self.level += 1
                self.setup()
        if key == aa.key.ESCAPE: # ESC重新加载
            if self.can_paused != False:
                self.in_settings_menu = False
                self.paused = not self.paused
                # self.setup()
                # print(self.paused)

    def on_mouse_press(self,x,y,button,modifiers):
        if self.can_paused:
            if self.paused and not self.in_settings_menu: # 主菜单
                if self.resume_button.is_clicked(x, y):
                    self.resume_button.action()
                elif self.restart_button.is_clicked(x, y):
                    self.restart_button.action()
                elif self.exit_button.is_clicked(x, y):
                    self.exit_button.action()
                elif self.settings_button.is_clicked(x,y):
                    self.in_settings_menu = True
                    self.settings_button.action()
            elif self.paused and self.in_settings_menu: # 次级菜单
                if self.main_menu_button.is_clicked(x,y):
                    self.main_menu_button.action()
                # 以下开发中
                elif self.save_game_button.is_clicked(x,y):
                    self.save_game_button.action()
                elif self.default_save_game.is_clicked(x,y):
                    self.default_save_game.action()
                elif self.sounds_button.is_clicked(x,y):
                    self.sounds_button.action()
    
            
    # 松开按键
    def on_key_release(self,key,modifires):
        if key in [aa.key.SPACE , aa.key.LCTRL , aa.key.W , aa.key.S]: # 纵坐标停止
            self.player.change_y = 0
        if key in [aa.key.A , aa.key.D]: # 横坐标停止
            self.player.change_x = 0

    # 检测是否碰撞砖块列表
    def is_on_brick(self):
        self.player.center_y -= 1
        result = self.player.collides_with_list(self.scene.name_mapping["砖块"])
        self.player.center_y += 1
        return result

    # 暂停菜单
    def draw_pause_menu(self):
        # 画暂停菜单的文本
        aa.draw_text("游戏暂停", screen_width / 2 - 100, screen_height / 2 + 50, aa.color.WHITE, 24)
        # 绘制按钮
        self.resume_button.draw()
        self.restart_button.draw()
        self.exit_button.draw()
        self.settings_button.draw()

    # 设置菜单
    def draw_settings_menu(self):
        # 菜单文本
        aa.draw_text("设置菜单", screen_width / 2 - 100, screen_height / 2 + 50, aa.color.WHITE, 24)
        # 绘制按钮
        self.main_menu_button.draw()
        self.save_game_button.draw()
        self.default_save_game.draw()
        self.sounds_button.draw()
        
    # 障碍物碰撞
    def is_collide_barrier(self):
        if self.scene.name_mapping.get("障碍物"): # 当没有障碍物时程序不会执行该函数
            result = self.player.collides_with_list(self.scene.name_mapping["障碍物"])
            return result

    # 金币碰撞
    def is_on_gold(self):
        if self.scene.name_mapping.get("金币"): # 照抄上段
            result = self.player.collides_with_list(self.scene.name_mapping["金币"])
            return result

    # 弹簧碰撞
    def is_on_spring(self):
        if self.scene.name_mapping.get("弹簧"): # 照抄上段
            self.player.center_y -= 1
            result = self.player.collides_with_list(self.scene.name_mapping["弹簧"])
            self.player.center_y += 1
            return result

    # 处理平台状态
    def deal_jump(self):
        current = self.is_on_brick()
        # 降落时
        if not self.pre_is_on_brick and current: # 上状态在空中且本状态在砖块 // 从天落地的瞬间
            for brick in current:
                # 更换数字
                brick.properties['num'] -= 1
                # 更换砖块
                brick_image = f"images/brick{brick.properties['num']}.png"
                brick.texture = aa.load_texture(brick_image)
                # 统计
                if brick.properties['num'] == 0:
                    self.zero_brick_list.append(brick)
        # 离开时
        elif self.pre_is_on_brick and not current: # 上状态在砖块且本状态在空中 // 从地上天的瞬间
            for brick in self.zero_brick_list:
                brick.kill()         
        # 重新赋值上个状态
        self.pre_is_on_brick = current

    # 绘制砖块数字
    def draw_brick_num(self):
        bricks = self.scene.name_mapping["砖块"]
        for brick in bricks:
            n = aa.Text(str(brick.properties["num"]), brick.center_x, brick.center_y, aa.color.DARK_BLUE,
                        font_size=15, anchor_x="center", anchor_y="center") # 加载平台文字
            n.draw() # 显示平台文字

    # 处理游戏状态
    def deal_game_status(self):
        # 过关
        if self.scene.name_mapping.get("金币"): # 金币存在
            if len(self.scene.name_mapping["砖块"]) == 0 and len(self.scene.name_mapping["金币"]) == 0:
                self.game_status.text = "WIN"
                if self.level >= max_level:
                    self.game_status.text = "WINNER"
        elif len(self.scene.name_mapping["砖块"]) == 0: # 金币不存在
            self.game_status.text = "WIN"
            if self.level >= max_level:
                self.game_status.text = "WINNER"    
        # 玩家死亡
        if self.player.top < 0 or self.is_collide_barrier(): # 玩家坐标小于0
            self.game_status.text = "LOST"
            self.setup()
        if self.is_on_gold():
            for gold in self.is_on_gold():
                gold.kill()
        if self.is_on_spring():
                self.player.change_y = 20
        # 通过
        if game_status_image[self.game_status.text] != "NONE": # 当状态不为空 //此时仅过关或通过能满足
            self.paused = True
            self.can_paused = False
            self.game_status.texture = aa.load_texture(game_status_image[self.game_status.text])
            # self.player.kill() # 玩家角色移除后视角仍能移动，代码作废

    # 相机跟随玩家
    def move_player_camera(self):
        camera_x = self.player.center_x - screen_width // 2
        camera_y = self.player.center_y - screen_height // 2
        if camera_x < 0 :
            camera_x = 0
        if camera_y < 0:
            camera_y = 0
        camera_pos = camera_x,camera_y
        self.player_camera.move(camera_pos)


w = MyGame()
w.setup()
w.run()
