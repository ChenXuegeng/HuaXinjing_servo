#!/usr/bin/env python3
'''
总线伺服舵机
> Python SDK设置舵机原点指令 Example <
--------------------------------------------------
 * 作者: 深圳市华馨京科技有限公司
 * 网站：https://fashionrobo.com/
 * 更新时间: 2025/07/24
--------------------------------------------------
'''
import time
import serial
import fashionstar_uart_sdk as uservo


SERVO_PORT_NAME =  '/dev/ttyUSB0' 
SERVO_BAUDRATE = 115200 
SERVO_IDS = (0,1 )  # 这里改成你的多个舵机 ID

# uart init
uart = serial.Serial(port=SERVO_PORT_NAME, baudrate=SERVO_BAUDRATE,parity=serial.PARITY_NONE, stopbits=1,bytesize=8,timeout=0)
control = uservo.UartServoManager(uart)

def print_angle(prefix, servo_id, angle):
	if angle is None:
		print("{} [ID:{}] 读取失败".format(prefix, servo_id), end='\n')
	else:
		print("{} [ID:{}] 当前角度: {:4.1f} °".format(prefix, servo_id, angle), end='\n')


for servo_id in SERVO_IDS:
	angle = control.query_servo_angle(servo_id)
	print_angle("操作前", servo_id, angle)

	# 只做卸力，不再设置原点，便于直接手动转动舵机
	# control.disable_torque(servo_id)

	# 让舵机停在当前位置（不再跟随控制指令），设置当前位置为新的原点
	control.stop_on_control_mode(servo_id, method=0x10, power=0)
	control.set_origin_point(servo_id)

	time.sleep(0.1)

	angle = control.query_servo_angle(servo_id)
	print_angle("设置新的原点后", servo_id, angle)


