#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
订阅 /servo_angles 话题并打印舵机角度的 ROS 节点。
"""
import rospy
from std_msgs.msg import Float64MultiArray


def on_angles(msg):
    angles = msg.data
    if not angles:
        rospy.logwarn("收到空角度数组")
        return
    angle_str = ", ".join(["{:.3f}".format(a) for a in angles])
    rospy.loginfo("收到舵机角度: [%s]", angle_str)


def main():
    rospy.init_node("servo_angle_subscriber", anonymous=True)

    topic = rospy.get_param("~topic", "/servo_angles")
    queue_size = rospy.get_param("~queue_size", 10)

    rospy.Subscriber(topic, Float64MultiArray, on_angles, queue_size=queue_size)
    rospy.loginfo("开始订阅话题: %s", topic)

    rospy.spin()


if __name__ == "__main__":
    main()
