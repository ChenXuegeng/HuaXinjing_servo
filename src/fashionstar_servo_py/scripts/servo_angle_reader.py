#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
读取华馨京舵机角度并发布 /servo_angles 话题的 ROS 节点。
"""
import rospy
import serial
from std_msgs.msg import Float64MultiArray
from fashionstar_uart_sdk import UartServoManager


DEFAULT_PORT = "/dev/ttyUSB0"
DEFAULT_BAUDRATE = 115200
DEFAULT_SERVO_IDS = [0, 1]
DEFAULT_NUM_SERVOS = 7
DEFAULT_RATE_HZ = 50
DEFAULT_TIMEOUT = 0


def open_manager(port, baudrate, timeout):
    uart = serial.Serial(
        port=port,
        baudrate=baudrate,
        parity=serial.PARITY_NONE,
        stopbits=1,
        bytesize=8,
        timeout=timeout,
    )
    return UartServoManager(uart)


def read_angle(manager, servo_id):
    return manager.query_servo_angle(servo_id)


def calibrate_zero(manager, servo_ids):
    zero_angles = {}
    for servo_id in servo_ids:
        angle = read_angle(manager, servo_id)
        zero_angles[servo_id] = angle if angle is not None else 0.0
    return zero_angles


def main():
    rospy.init_node("servo_angle_reader", anonymous=True)

    port = rospy.get_param("~port", DEFAULT_PORT)
    baudrate = rospy.get_param("~baudrate", DEFAULT_BAUDRATE)
    servo_ids = rospy.get_param("~servo_ids", DEFAULT_SERVO_IDS)
    num_servos = rospy.get_param("~num_servos", DEFAULT_NUM_SERVOS)
    rate_hz = rospy.get_param("~rate", DEFAULT_RATE_HZ)
    timeout = rospy.get_param("~timeout", DEFAULT_TIMEOUT)

    if not servo_ids:
        rospy.logerr("未提供舵机 ID 列表，请设置 ~servo_ids 为非空列表。")
        return

    try:
        manager = open_manager(port, baudrate, timeout)
        rospy.loginfo("串口已打开: %s @ %d", port, baudrate)
    except serial.SerialException as exc:
        rospy.logerr("串口打开失败: %s", exc)
        return

    zero_angles = calibrate_zero(manager, servo_ids)
    rospy.loginfo("零点标定完成，舵机 ID: %s", servo_ids)

    pub = rospy.Publisher("/servo_angles", Float64MultiArray, queue_size=10)
    rate = rospy.Rate(rate_hz)

    angles = [0.0] * int(num_servos)

    while not rospy.is_shutdown():
        for servo_id in servo_ids:
            angle = read_angle(manager, servo_id)
            if angle is None:
                rospy.logwarn("舵机 %d 读取失败", servo_id)
                continue
            if 0 <= servo_id < len(angles):
                angles[servo_id] = angle - zero_angles.get(servo_id, 0.0)

        pub.publish(Float64MultiArray(data=angles))
        rate.sleep()


if __name__ == "__main__":
    main()
