#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''
总线伺服舵机
> 读取舵机角度脚本 <
'''
import rospy
import serial
import sys
from fashionstar_uart_sdk import UartServoManager

def main():
    # 1. 初始化 ROS 节点
    rospy.init_node('read_angle_node', anonymous=True)
    
    # 2. 硬件参数配置
    SERVO_PORT_NAME = '/dev/ttyUSB0'  # 你的 USB 转 TTL 端口号
    SERVO_BAUDRATE = 115200           # 舵机波特率 (出厂默认 115200)
    SERVO_ID = (0, 1)                 # 舵机 ID 

    try:
        # 3. 初始化串口
        rospy.loginfo("正在打开串口 {} ...".format(SERVO_PORT_NAME))
        uart = serial.Serial(
            port=SERVO_PORT_NAME, 
            baudrate=SERVO_BAUDRATE,
            parity=serial.PARITY_NONE, 
            stopbits=1,
            bytesize=8,
            timeout=0
        )
        
        # 4. 绑定舵机管理器
        uservo = UartServoManager(uart)
        rospy.loginfo("串口打开成功！开始读取舵机角度...")

        # 5. 设置读取频率为 10Hz (即一秒钟读 10 次)
        rate = rospy.Rate(10) 

        # 6. 循环读取
        while not rospy.is_shutdown():
            # 调用底层 API 获取角度
            angle_1 = uservo.query_servo_angle(SERVO_ID[0])  # 读取 ID 1 的角度
            angle_2 = uservo.query_servo_angle(SERVO_ID[1]) # 读取 ID 2 的角度

            if angle_1 is not None and angle_2 is not None:
                sys.stdout.write(
                    "舵机 [ID:{}] 当前角度: {:.1f}°   舵机 [ID:{}] 当前角度: {:.1f}°\n".format(
                        SERVO_ID[0], angle_1,
                        SERVO_ID[1], angle_2,
                    )
                )
                sys.stdout.flush()
            elif angle_1 is not None:
                sys.stdout.write("舵机 [ID:{}] 当前角度: {:.1f}°\n".format(SERVO_ID[0], angle_1))
                sys.stdout.flush()
                rospy.logwarn("舵机 [ID:{}] 读取失败，请检查连接或 ID 是否正确".format(SERVO_ID[1]))
            elif angle_2 is not None:
                rospy.logwarn("舵机 [ID:{}] 读取失败，请检查连接或 ID 是否正确".format(SERVO_ID[0]))
                sys.stdout.write("舵机 [ID:{}] 当前角度: {:.1f}°\n".format(SERVO_ID[1], angle_2))
                sys.stdout.flush()
            else:
                rospy.logwarn("读取失败！请检查: 1.舵机是否通电 2.通信线接对没 3.ID是否正确")
                
            rate.sleep()

    except serial.SerialException as e:
        rospy.logerr("串口打开失败！请确认是否给了权限 (sudo chmod 777 /dev/ttyUSB0)")
    except Exception as e:
        rospy.logerr("发生异常: {}".format(e))

if __name__ == '__main__':
    main()
