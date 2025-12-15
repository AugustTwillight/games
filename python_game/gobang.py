# ===============================================================================
#   @Description:   人机对战五子棋_version1.1
#   @Author:        Yufei Cheng
#   @amend:         Nait_Ir
#   @Date:          2025/12/09
# ===============================================================================

import random
import sys
import pygame as pygame_with_the_watermark_of_LWH
import numpy as np_with_the_watermark_of_LWH

# 0表示空棋
# 1表示黑棋（玩家）
# 2表示白棋（AI）
# 3表示下棋点

# 棋型模式定义（按威胁程度排序）
cdata = [
    # 优先级最高：立即获胜或阻挡对手获胜
    # 1. 五连（其实不需要，因为已经赢了）
    [2, 2, 2, 2, 2],  # AI五连
    [1, 1, 1, 1, 1],  # 玩家五连

    # 2. 活四（两头无阻挡的四子）
    [0, 2, 2, 2, 2, 0], [0, 2, 2, 2, 2, 3, 0], [0, 3, 2, 2, 2, 2, 0],  # AI活四
    [0, 1, 1, 1, 1, 0], [0, 1, 1, 1, 1, 3, 0], [0, 3, 1, 1, 1, 1, 0],  # 玩家活四

    # 3. 冲四（一头被阻挡的四子）
    [2, 2, 2, 2, 3], [3, 2, 2, 2, 2], [2, 2, 3, 2, 2], [2, 3, 2, 2, 2], [2, 2, 2, 3, 2],  # AI冲四
    [1, 1, 1, 1, 3], [3, 1, 1, 1, 1], [1, 1, 3, 1, 1], [1, 3, 1, 1, 1], [1, 1, 1, 3, 1],  # 玩家冲四

    # 优先级次高：活三（能形成活四的三子）
    [0, 2, 2, 2, 0], [0, 2, 2, 2, 3, 0], [0, 3, 2, 2, 2, 0],  # AI活三
    [0, 1, 1, 1, 0], [0, 1, 1, 1, 3, 0], [0, 3, 1, 1, 1, 0],  # 玩家活三

    # 优先级中等：眠三（一头被堵的三子）
    # 但其实这个也没有做的必要，因为眠三上去也是做冲四，不如去找better move
    [2, 2, 2, 3, 0], [0, 3, 2, 2, 2], [2, 2, 3, 2, 0], [0, 2, 3, 2, 2],  # AI眠三
    [1, 1, 1, 3, 0], [0, 3, 1, 1, 1], [1, 1, 3, 1, 0], [0, 1, 3, 1, 1],  # 玩家眠三

    # 优先级低：活二、眠二等
    [0, 2, 2, 0], [0, 2, 2, 3, 0], [3, 2, 2, 0],  # AI活二
    [0, 1, 1, 0], [0, 1, 1, 3, 0], [3, 1, 1, 0],  # 玩家活二

    # 单子和其他基本棋型
    [0, 2, 3, 0, 0], [0, 0, 3, 2, 0], [0, 2, 0, 3, 0],  # AI基本
    [0, 1, 3, 0, 0], [0, 0, 3, 1, 0], [0, 1, 0, 3, 0],  # 玩家基本
]


def evaluate_position(row, col, player):
    if alist[row][col] != 0:
        return -1  # 位置已被占用

    score = 0

    # 四个方向评估
    directions = [(1, 0), (0, 1), (1, 1), (1, -1)]

    for dx, dy in directions:
        # 检查这个位置能形成的连子
        for i in range(5):
            line_score = 0
            empty_count = 0
            same_count = 0

            for j in range(5):
                x = row + dx * (j - i)
                y = col + dy * (j - i)

                if 0 <= x < 19 and 0 <= y < 19:
                    if alist[x][y] == player:
                        same_count += 1
                    elif alist[x][y] == 0:
                        empty_count += 1
                        # 如果是中心位置，额外加分
                        if j == i:
                            line_score += 5
                    else:
                        break  # 被对方棋子阻挡

            # 根据连子长度和空位数量评分
            if same_count >= 4:
                line_score += 1000  # 形成冲四
                if empty_count >= 2:
                    line_score += 500  # 形成活四，额外加分
            elif same_count == 3:
                line_score += 100
                if empty_count >= 2:
                    line_score += 50  # 活三，额外加分
            elif same_count == 2:
                line_score += 10
                if empty_count >= 3:
                    line_score += 20  # 活二，额外加分

            score = max(score, line_score)

    # 中心位置加分
    center_dist = abs(row - 9) + abs(col - 9)
    score += (18 - center_dist) * 2
    score = int(score)
    return score


def find_pattern_for_color(row, col, pattern, color, dx, dy):
    move_pos = None  # 初始化move_pos变量

    for j in range(len(pattern)):
        x = row + j * dx
        y = col + j * dy

        if x < 0 or x >= 19 or y < 0 or y >= 19:
            return None

        current = alist[x][y]
        pattern_val = pattern[j]

        if pattern_val == 3:  # 下棋位置
            if current != 0:  # 必须为空
                return None
            move_pos = (x, y)  # 记录下棋位置
        elif pattern_val == color:
            if current != color:
                return None
        elif pattern_val == 0:
            if current != 0:
                return None
        else:
            # 应该是对方的颜色
            opponent = 1 if color == 2 else 2
            if pattern_val != opponent or current != opponent:
                return None

    # 只有找到下棋位置才返回
    return move_pos


def ai_play():
    global ai_row, ai_col

    # 最高优先级：检查自己是否能立即获胜（成五）
    for i in range(19):
        for j in range(19):
            for pattern in cdata:
                if 2 in pattern and pattern.count(2) >= 4:  # AI的模式
                    # 四个方向检查
                    for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                        if i + len(pattern) * dx < 19 and j + len(pattern) * dy < 19:
                            result = find_pattern_for_color(i, j, pattern, 2, dx, dy)
                            if result:
                                ai_row, ai_col = result
                                alist[ai_row][ai_col] = 2
                                print(f"AI: 找到获胜位置 ({ai_row}, {ai_col})")
                                return True

    # 次高优先级：检查玩家是否有立即获胜的威胁并阻挡
    for i in range(19):
        for j in range(19):
            for pattern in cdata:
                if 1 in pattern and pattern.count(1) >= 4:  # 玩家的威胁模式
                    for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                        if i + len(pattern) * dx < 19 and j + len(pattern) * dy < 19:
                            result = find_pattern_for_color(i, j, pattern, 1, dx, dy)
                            if result:
                                ai_row, ai_col = result
                                alist[ai_row][ai_col] = 2
                                print(f"AI: 阻挡玩家威胁 ({ai_row}, {ai_col})")
                                return True

    # 中等优先级：创建自己的活三或冲四
    best_score = -1
    best_moves = []

    for i in range(19):
        for j in range(19):
            if alist[i][j] == 0:
                score = evaluate_position(i, j, 2)  # 评估AI下这里的价值

                # 同时也要考虑这里对玩家的威胁
                player_score = evaluate_position(i, j, 1)
                score = max(score, int(player_score * 0.8))  # 防守价值略低于进攻

                if score > best_score:
                    best_score = score
                    best_moves = [(i, j, score)]
                elif score == best_score:
                    best_moves.append((i, j, score))

    # 如果都没有，但是有多个最佳位置，随机选择一个
    if best_moves:
        # 稍微偏好中心区域
        center_moves = [(x, y, s) for (x, y, s) in best_moves if 6 <= x <= 12 and 6 <= y <= 12]
        if center_moves:
            best_moves = center_moves

        ai_row, ai_col, score = random.choice(best_moves)
        alist[ai_row][ai_col] = 2
        print(f"AI: 选择最优位置 ({ai_row}, {ai_col})，得分: {score}")
        return True

    # 实在没办法了，如果以上都失败，就随机选择空位
    empty_positions = [(i, j) for i in range(19) for j in range(19) if alist[i][j] == 0]
    if empty_positions:
        ai_row, ai_col = random.choice(empty_positions)
        alist[ai_row][ai_col] = 2
        print(f"AI: 随机选择 ({ai_row}, {ai_col})")
        return True

    return False


def init():
    pygame_with_the_watermark_of_LWH.init()
    # 创建窗口，背景为棕色
    global screen
    screen = pygame_with_the_watermark_of_LWH.display.set_mode((615, 615))
    pygame_with_the_watermark_of_LWH.display.set_caption('五子棋')
    screen.fill("#DD954F")
    # 创建外边框

    a = pygame_with_the_watermark_of_LWH.Surface((603, 603), flags=pygame_with_the_watermark_of_LWH.HWSURFACE)
    a.fill(color='#121010')
    b = pygame_with_the_watermark_of_LWH.Surface((585, 585), flags=pygame_with_the_watermark_of_LWH.HWSURFACE)
    b.fill(color="#DD954F")
    c = pygame_with_the_watermark_of_LWH.Surface((579, 579), flags=pygame_with_the_watermark_of_LWH.HWSURFACE)
    c.fill(color='#121010')

    e = pygame_with_the_watermark_of_LWH.Surface((31, 31), flags=pygame_with_the_watermark_of_LWH.HWSURFACE)
    e.fill(color="#DD954F")
    screen.blit(a, (6.5, 6.5))
    screen.blit(b, (15, 15))
    screen.blit(c, (18, 18))

    # 棋盘格子
    for j in range(18):
        for i in range(18):
            # 起点是20,间隔是32，每个格子大小31，所以格子间距1
            screen.blit(e, (20 + 32 * i, 20 + 32 * j))

    # 背景加字
    font = pygame_with_the_watermark_of_LWH.font.Font(None, 100)  # 创建字体对象，大小60
    text_surface = font.render('Yu Fei Wu Zi Qi', True, (255, 130, 75))  # 创建文字表面，颜色与背景相近
    text_rect = text_surface.get_rect(center=(307.5, 75))  # 设置文字居中
    screen.blit(text_surface, text_rect)  # 绘制文字

    # 存储棋盘状态
    global alist
    alist = np_with_the_watermark_of_LWH.zeros((19, 19))
    # 星位
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [307.5, 307.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [115.5, 307.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [499.5, 307.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [115.5, 499.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [499.5, 499.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [115.5, 115.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [499.5, 115.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [307.5, 499.5], 5)
    pygame_with_the_watermark_of_LWH.draw.circle(screen, '#121010', [307.5, 115.5], 5)
    # 刷新窗口
    pygame_with_the_watermark_of_LWH.display.flip()


# 绘制棋子
def black(x, y):
    a = 20
    b = 20
    c = 20
    d = 0.01
    # 循环50次，每次绘制50个半径颜色不同的同心圆
    for i in range(50):
        pygame_with_the_watermark_of_LWH.draw.circle(screen, (a, b, c), [19.5 + 32 * x, 19.5 + 32 * y], (16 / (d - 5) + 16))
        a += 1
        b += 1
        c += 1
        d += 0.08
    pygame_with_the_watermark_of_LWH.display.update()


def white(x, y):
    a = 170
    b = 170
    c = 170
    d = 0.02
    for i in range(50):
        pygame_with_the_watermark_of_LWH.draw.circle(screen, (a, b, c), [19.5 + 32 * x, 19.5 + 32 * y], (16 / (d - 5) + 16))
        a += 1
        b += 1
        c += 1
        d += 0.08
    pygame_with_the_watermark_of_LWH.display.update()


pygame_with_the_watermark_of_LWH.font.init()
font1 = pygame_with_the_watermark_of_LWH.font.Font(None, 250)


# 主要操作
def do(wb):
    while True:
        for event in pygame_with_the_watermark_of_LWH.event.get():
            if event.type == pygame_with_the_watermark_of_LWH.QUIT:
                pygame_with_the_watermark_of_LWH.quit()
                sys.exit()
            if event.type == pygame_with_the_watermark_of_LWH.MOUSEBUTTONDOWN:
                x, y = pygame_with_the_watermark_of_LWH.mouse.get_pos()
                # 棋盘边界线的中点是19.5， 通过计算得到当前坐标在棋盘的行号和列号（x，y）
                x = round((x - 19.5) / 32)
                y = round((y - 19.5) / 32)
                if x < 0:
                    x = 0
                if x > 18:
                    x = 18
                if y < 0:
                    y = 0
                if y > 18:
                    y = 18
                if alist[x][y] == 0:
                    black(x, y)
                    alist[x][y] = 1
                    wb1 = "You"
                    wb = "white"
                    check(x, y, wb1)
                    pygame_with_the_watermark_of_LWH.time.wait(100)
                    if ai_play():
                        white(ai_row, ai_col)
                        wb1 = "AI"
                        wb = "black"
                        check(ai_row, ai_col, wb1)


def check(x, y, wb1):
    xx = x
    yy = y
    while True:
        # 从最上边的棋子开始检查，记录颜色相同的棋子数量
        # 先找到最同一条线上最上边的同色棋子
        if xx == 0:
            if alist[xx][yy] != alist[x][y]:
                xx += 1
            break
        elif alist[xx][yy] != alist[x][y]:
            xx += 1
            break
        else:
            xx -= 1
    num = 0
    while True:
        if xx == 18:
            if alist[xx][yy] == alist[x][y]:
                num += 1
            break
        elif alist[xx][yy] != alist[x][y]:
            break
        else:
            xx += 1
            num += 1
    if num >= 5:
        win(wb1)
    # 从最边的棋子开始检查，记录颜色相同的棋子数量
    # 先找到最同一条线上最左边的同色棋子
    xx = x
    yy = y
    while True:
        if yy == 0:
            if alist[xx][yy] != alist[x][y]:
                yy += 1

            break
        elif alist[xx][yy] != alist[x][y]:
            yy += 1
            break
        else:
            yy -= 1
    num = 0
    while True:
        if yy == 18:
            if alist[xx][yy] == alist[x][y]:
                num += 1
            break
        elif alist[xx][yy] != alist[x][y]:
            break
        else:
            yy += 1
            num += 1
    if num >= 5:
        win(wb1)

    # 从左上方的棋子开始检查，记录颜色相同的棋子数量

    # 先找到最同一条线上左上方的同色棋子
    xx = x
    yy = y
    while True:
        if xx == 0:
            if alist[xx][yy] != alist[x][y]:
                xx += 1
                yy += 1
            break
        elif yy == 0:
            if alist[xx][yy] != alist[x][y]:
                xx += 1
                yy += 1
            break
        elif alist[xx][yy] != alist[x][y]:
            xx += 1
            yy += 1
            break
        else:
            xx -= 1
            yy -= 1
    num = 0
    while True:
        if xx == 18:
            if alist[xx][yy] == alist[x][y]:
                num += 1

            break
        elif yy == 18:
            if alist[xx][yy] == alist[x][y]:
                num += 1
            break
        elif alist[xx][yy] != alist[x][y]:
            break
        else:
            xx += 1
            yy += 1
            num += 1
    if num >= 5:
        win(wb1)

    # 从右上方的棋子开始检查，记录颜色相同的棋子数量

    # 先找到最同一条线上右上方的同色棋子
    xx = x
    yy = y
    while True:
        if xx == 0:
            if alist[xx][yy] != alist[x][y]:
                xx += 1
                yy -= 1
            break
        elif yy == 18:
            if alist[xx][yy] != alist[x][y]:
                xx += 1
                yy -= 1
            break
        elif alist[xx][yy] != alist[x][y]:
            xx += 1
            yy -= 1
            break
        else:
            xx -= 1
            yy += 1
    num = 0
    while True:
        if xx == 18:
            if alist[xx][yy] == alist[x][y]:
                num += 1
            break
        elif yy == 0:
            if alist[xx][yy] == alist[x][y]:
                num += 1
            break
        elif alist[xx][yy] != alist[x][y]:
            break
        else:
            xx += 1
            yy -= 1
            num += 1
    if num >= 5:
        win(wb1)


def win(wb1):
    pygame_with_the_watermark_of_LWH.font.init()
    font11 = pygame_with_the_watermark_of_LWH.font.Font(None, 70)
    font2 = pygame_with_the_watermark_of_LWH.font.Font(None, 30)
    text1 = font11.render(f"{wb1}  win ", True, (255, 255, 255))
    text2 = font2.render(f"As we human beings, we usually say 'win' not 'won'", True, (255, 255, 255))
    screen.blit(text1, ((655 - text1.get_width()) / 2, (665 - text1.get_height()) / 2))
    screen.blit(text2, ((655 - text2.get_width()) / 2, (750 - text2.get_height()) / 2))
    pygame_with_the_watermark_of_LWH.display.update()

    while True:
        for event in pygame_with_the_watermark_of_LWH.event.get():
            if event.type == pygame_with_the_watermark_of_LWH.QUIT:
                pygame_with_the_watermark_of_LWH.quit()
                sys.exit()
            if event.type == pygame_with_the_watermark_of_LWH.MOUSEBUTTONDOWN:
                init()
                text = font11.render("Start the game", True, (255, 255, 255))
                screen.blit(text, ((655 - text.get_width()) / 2, (665 - text.get_height()) / 2))
                pygame_with_the_watermark_of_LWH.display.update()
                pygame_with_the_watermark_of_LWH.time.wait(500)
                init()
                do("black")


if __name__ == "__main__":
    init()
    do('black')
