import cv2
import mediapipe as mp 

import numpy as np 
from PIL import Image,ImageDraw,ImageFont
from win32com.client import Dispatch
import threading
import random
import time

#语音
spk = Dispatch("SAPI.SpVoice")
#中文
def put_chinese_text(img,text,pos=(30,40),color=(0,255,0),font_size=40):
	img_pi1 = Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
	draw = ImageDraw.Draw(img_pi1)
	font = ImageFont.truetype("msyh.ttc",font_size)
	draw.text(pos,text,font=font,fill=color)
	return cv2.cvtColor(np.array(img_pi1),cv2.COLOR_RGB2BGR)
#判断手势
def get_gesture(hand_landmarks):
	# print(hand_landmarks)
	tips=[8,12,16,20]
	pies=[6,10,14,18]

	fingers = []
	for tip,pie in zip(tips,pies):
		# print(tip,pie)
		if hand_landmarks.landmark[tip].y <hand_landmarks.landmark[pie].y:
			fingers.append(1)
		else:
			fingers.append(0)

	if fingers == [0,0,0,0]:
		return "2"
	elif fingers == [1,1,0,0]:
		return "1"
	elif fingers == [1,1,1,1]:
		return "3"
	elif fingers == [0,1,0,0]:
		return "4"
	else:
		return None
def speak(text):
	def run():
		try:
			spk.Speak(text)
		except:
			pass
	t= threading.Thread(target=run,daemon=True)
	t.start()
#电脑出拳
def computer_play():
	return random.choice(["剪刀","石头","布"])
#判断输赢
def judge(player,computer):
	if player == computer:
		return "平局"
	elif(player =="石头"and computer=="剪刀")or(player =="剪刀"and computer=="布")or(player=="布"and computer=="石头"):
		return "你赢了"
	else:
		return "你输了"
# 图片
def load_icon(path,size=(80,80)):
	icon=cv2.imread(path,cv2.IMREAD_UNCHANGED)
	if icon is None:
		return None
	icon = cv2.resize(icon,size)
	return icon
def overlay_icon(frame,icon,position):
	if icon is None:
		return frame
	x,y = position
	h,w = icon.shape[:2]
	if y+h > frame.shape[0] or x+w > frame.shape[1]:
		return frame
	if icon.shape[2]==4:
		alpha = icon[:,:,3]/255.0
		roi = frame[y:y+h,x:x+w]
		for c in range(3):
			roi[:, :, c] = roi[:, :, c] * (1 - alpha) + icon[:, :, c] * alpha
		frame[y:y+h, x:x+w] = roi
	else:
		frame[y:y+h, x:x+w] = icon[:, :, :3]
	return frame


#初始化
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

#语音播报开关
hands = mp_hands.Hands(
	static_image_mode=False,
	max_num_hands=1,#hand_landmoarks 1=最大是21点，2=42
	min_detection_confidence=0.7,
	min_tracking_confidence = 0.7
)
#游戏变量
player_score=0
computer_score=0
game_state = "waiting"
spoken =False      # waiting 等出拳 / showing 显示结果
result_text = ""
player_choice = ""
computer_choice = ""
show_start = 0
SHOW_TIME = 3  


icon_rock = load_icon("2.png", (80, 80))
icon_scissors = load_icon("1.png", (80, 80))
icon_paper = load_icon("3.png", (80, 80))
icon_map = {"石头": icon_rock, "剪刀": icon_scissors, "布": icon_paper}
cap = cv2.VideoCapture(0,cv2.CAP_DSHOW)
has_spoken = False 

while True:
	ret,frame = cap.read() #bo1,(w,h,rgb)
	if not ret:
		break
	frame = cv2.flip(frame,1)
	rgb = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
	result = hands.process(rgb)

	if result.multi_hand_landmarks:
		hand_landmarks = result.multi_hand_landmarks[0]
		mp_draw.draw_landmarks(
			frame,
			hand_landmarks,
			mp_hands.HAND_CONNECTIONS
		)

                 #等待出拳
	if game_state == "waiting":
		handtext = "未检测到手"
		if result.multi_hand_landmarks:
			g = get_gesture(hand_landmarks)
			if g == "1":
				handtext = "剪刀"
			elif g == "2":
				handtext = "石头"
			elif g == "3":
				handtext = "布"
			elif g =="4":
				speak("拜拜")
				break

                 #开始pk
		if handtext != "未检测到手":
			player_choice = handtext
			computer_choice = computer_play()
			result_text = judge(player_choice, computer_choice)
			if result_text == "你赢了":
				player_score += 1
			elif result_text == "你输了":
				computer_score += 1
			
			game_state = "showing"
			show_start = time.time()
		else:
			frame = put_chinese_text(frame, "请出拳", (30, 40))
			frame = put_chinese_text(frame, f"比分  你:{player_score}  电脑:{computer_score}", (30, 100))
    # ========== 状态2：显示结果 ==========
	elif game_state == "showing":
		remaining = max(0, int(SHOW_TIME - (time.time() - show_start)))
		frame = put_chinese_text(frame, "你:", (30, 40), (0, 255, 0), 40)
		frame = overlay_icon(frame, icon_map.get(player_choice), (120, 35))
		frame = put_chinese_text(frame, "电脑:", (300, 40), (0, 0, 255), 40)
		frame = overlay_icon(frame, icon_map.get(computer_choice), (410, 35))

		if result_text == "你赢了":
			color = (0, 255, 0)
		elif result_text == "你输了":
			color = (0, 0, 255)
		else:
			color = (0, 255, 255)
		frame = put_chinese_text(frame, result_text, (30, 100), color, 60)
		frame = put_chinese_text(frame, f"比分  你:{player_score}  电脑:{computer_score}", (30, 180))
		frame = put_chinese_text(frame, f"{remaining}秒后继续", (30, 240))

		if not spoken:
			if result_text == "你赢了":
				speak("victory")
			elif result_text == "你输了":
				speak("Defeat")
			else:
				speak("平局")
			spoken = True

        # 3秒后回到等待
		if time.time() - show_start >= SHOW_TIME:
			game_state = "waiting"
			spoken = False
		cv2.imshow("checkhand",frame)
	if cv2.waitKey(1) & 0xFF == ord('q'):
		break

cap.release()
cv2.destroyAllWindows()
	