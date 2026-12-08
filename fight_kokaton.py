import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.img = __class__.imgs[tuple(sum_mv)]
        screen.blit(self.img, self.rct)


class Beam:
    """
    こうかとんが放つビームに関するクラス
    """
    def __init__(self, bird:"Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        self.img = pg.image.load(f"fig/beam.png")
        self.rct = self.img.get_rect()
        self.rct.centery = bird.rct.centery
        self.rct.left = bird.rct.right
        self.vx, self.vy = +5, 0

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        if check_bound(self.rct) == (True, True):
            self.rct.move_ip(self.vx, self.vy)
            screen.blit(self.img, self.rct)    


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)

# 追加機能1:撃ち落とした爆弾の数を表示するScoreクラス
class Score:
    """
    打ち落とした爆弾の数を表示するスコアに関するクラス
    """
    def __init__(self):
        """
        スコア表示用のフォント, 色, 初期スコア, 文字列Surfaceと座標を設定する
        """
        self.fonto = pg.font.Font(None, 50)  #フォントサイズ50
        self.color = (0, 0, 255)  #文字の色を青(0,0,255)
        self.score = 0  #スコアの初期値
        self.img = self.fonto.render(f"Score: {self.score}",0, self.color)  #初期スコアのSurfaceを生成
        self.rct = self.img.get_rect()  #Rectを取得
        self.rct.center = (100, HEIGHT - 50)  #画面左下の中心座標に配置

    def update(self, screen: pg.Surface):
        """
        現在のスコアを表示する文字列Surfaceを生成し, 画面に転送する
        引数 screen：画面Surface
        """
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)  #最新スコアでSurfaceを生成
        screen.blit(self.img, self.rct)  #スコア表示のSurfaceを画面に描画    

# 追加機能3: 爆弾打ち落とし時の爆発エフェクトクラス
class Explosion:
    """
    爆発エフェクトに関するクラス
    """
    def __init__(self, bomb: "Bomb"):
        """
        爆発画像Surfaceリスト, 中心座標, 表示時間(life)を設定する
        引数 bomb：爆発した爆弾（Bombインスタンス）
        """
        img0 = pg.image.load("fig/explosion.gif")  #explosion.gifを読み込み
        img1 = pg.transform.flip(img0, True, True)  #上下左右に反転したSurfaceを生成
        self.imgs = [img0, img1]  #2つのSurfaceをリストに格納
        self.rct = self.imgs[0].get_rect()  #爆発画像のRectを取得
        self.rct.center = bomb.rct.center  #爆発した爆弾の中心座標を設定
        self.life = 30  #爆発の表示時間を設定

    def update(self, screen: pg.Surface):
        """
        爆発経過時間を減算し，残り時間が正なら画像を切り替えて描画する
        引数 screen：画面Surface
        """
        self.life -= 1  #表示時間lifeを1減算
        if self.life > 0:  #lifeが正の間だけ描画
            #5フレームごとに画像を切り替えて目がチラチラしないようにする
            idx = (self.life // 5) % len(self.imgs)
            screen.blit(self.imgs[idx], self.rct)

def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))    
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    # bomb = Bomb((255, 0, 0), 10)
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    beams = []  #Beamクラスのインスタンスを複数扱うための空リスト
    explosions = []  #Explosionインスタンス用の空リスト
    score = Score()  #Scoreインスタンスを生成
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                # スペースキー押下でBeamクラスのインスタンス生成
                beams.append(Beam(bird))            
        screen.blit(bg_img, [0, 0])

        for bomb in bombs:
            if bird.rct.colliderect(bomb.rct):
                # ゲームオーバー時に，こうかとん画像を切り替え，1秒間表示させる
                bird.change_img(8, screen)
                fonto = pg.font.Font(None, 80)
                txt = fonto.render("Game Over", True, (255, 0, 0))
                screen.blit(txt, [WIDTH//2-150, HEIGHT//2])
                score.update(screen)  #ゲームオーバー画面でも表示
                pg.display.update()
                time.sleep(1)
                return
        #追加機能2: 複数ビームと複数爆弾の衝突判定    
        for iidx, beam in enumerate(beams):
            if beam is None:
                continue
            for idx, bomb in enumerate(bombs):
                if bomb is not None and beam.rct.colliderect(bomb.rct):
                    explosions.append(Explosion(bomb))  #衝突した爆弾の位置でExplosionを生成しリストに追加
                    beams[iidx] = None
                    bombs[idx] = None
                    score.score += 1  # 新たなクラスを定義しないので無条件で1点加算
                    bird.change_img(6, screen)
                    pg.display.update()
                    break

        #追加機能2: Noneでないビームだけを残し、画面外に出たビームも削除する
        beams = [beam for beam in beams if beam is not None]
        bombs = [bomb for bomb in bombs if bomb is not None]
        explosions = [exp for exp in explosions if exp.life > 0]  #lifeが0より大きいExplosionだけを残す

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        for beam in beams:
            beam.update(screen)
        # 追加機能2: 画面の範囲外に出たらリストから削除する
        beams = [beam for beam in beams if check_bound(beam.rct) == (True, True)]   
        for bomb in bombs:
            bomb.update(screen)
        # 追加機能3: 爆発エフェクトのupdateを呼び出して描画
        for exp in explosions: 
            exp.update(screen)
        score.update(screen)  #スコアを描画
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()