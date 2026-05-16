#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
读取舵机电流并转换为扭矩

使用示例:
python convert_current_to_torque.py --port /dev/ttyUSB0 --id 0 --kt 0.01
python convert_current_to_torque.py --loop --interval 0.5 --kt 0.02
"""
import time
import argparse
import serial
import fashionstar_uart_sdk as uservo

# ==================== 硬件参数配置 ====================
SERVO_PORT_NAME = '/dev/ttyUSB0'  # USB 转 TTL 端口号
SERVO_BAUDRATE = 115200           # 舵机波特率 (出厂默认 115200)
SERVO_ID = 1                      # 舵机 ID (出厂默认 0)
TORQUE_CONSTANT = 2.45 / 3.0      # 扭矩常数 Kt (Nm/A) - 官网参数估算
IDLE_CURRENT = 0.03               # 空载电流 (A) - 舵机维持位置时的基础待机电流
READ_INTERVAL = 0.5               # 读取间隔 (秒)
# ===================================================


def parse_args():
    """解析命令行参数"""
    p = argparse.ArgumentParser(description="读取舵机电流并估算扭矩 (公式: 扭矩 = (电流 - 空载电流) × Kt)")
    p.add_argument('--port', '-p', default=SERVO_PORT_NAME, help='串口端口 (默认: {})'.format(SERVO_PORT_NAME))
    p.add_argument('--baud', '-b', type=int, default=SERVO_BAUDRATE, help='波特率 (默认: {})'.format(SERVO_BAUDRATE))
    p.add_argument('--id', '-i', type=int, default=SERVO_ID, help='舵机 ID (默认: {})'.format(SERVO_ID))
    p.add_argument('--kt', type=float, default=TORQUE_CONSTANT, help='扭矩常数 Kt (Nm/A) (默认: {:.3f})'.format(TORQUE_CONSTANT))
    p.add_argument('--idle', type=float, default=IDLE_CURRENT, help='空载电流 (A) (默认: {:.3f})'.format(IDLE_CURRENT))
    p.add_argument('--loop', action='store_true', help='持续读取模式')
    p.add_argument('--interval', type=float, default=READ_INTERVAL, help='读取间隔(秒) (默认: {})'.format(READ_INTERVAL))
    return p.parse_args()


def open_manager(port, baud):
    """打开串口并初始化舵机管理器"""
    uart = serial.Serial(port=port, baudrate=baud, parity=serial.PARITY_NONE, stopbits=1, bytesize=8, timeout=0)
    return uservo.UartServoManager(uart)


def read_current(control, servo_id):
    """读取舵机电流 (单位: 安培 A)"""
    return control.query_current(servo_id)


def main():
    """主程序：读取电流并估算扭矩"""
    args = parse_args()
    
    # 1. 初始化串口
    try:
        print("正在打开串口 {} ...".format(args.port))
        control = open_manager(args.port, args.baud)
        print("串口打开成功！")
    except Exception as e:
        print("串口打开失败！请确认: 1.串口号是否正确 2.是否给了权限 (sudo chmod 777 /dev/ttyUSB0)")
        print("错误信息: {}".format(e))
        return

    def print_torque():
        """读取一次电流并打印估算扭矩"""
        try:
            current = read_current(control, args.id)
        except Exception as e:
            print("读取失败！请检查: 1.舵机是否通电 2.通信线接对没 3.ID是否正确")
            print("错误信息: {}".format(e))
            return
        # 公式：扭矩 = (实际电流 - 空载电流) × Kt，若结果 < 0 则归零
        net_current = max(0, current - args.idle)
        torque = net_current * args.kt
        # print("舵机 [ID:{}] 原始电流: {:.3f}A | 空载电流: {:.3f}A | 负载电流: {:.3f}A -> 估算扭矩: {:.6f}Nm (Kt={:.3f}Nm/A)".format(
        #     args.id, current, args.idle, net_current, torque, args.kt))
        print("舵机 [ID:{}] 负载电流: {:.3f}A -> 估算扭矩: {:.6f}Nm (Kt={:.3f}Nm/A)".format(
        args.id, current, args.idle, net_current, torque, args.kt))

    # 2. 运行模式选择
    if args.loop:
        # 持续读取模式
        print("进入持续读取模式 (每 {:.1f} 秒读取一次，按 Ctrl+C 停止)...".format(args.interval))
        try:
            while True:
                print_torque()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print('\n已停止')
    else:
        # 单次读取模式
        print_torque()


if __name__ == '__main__':
    main()
