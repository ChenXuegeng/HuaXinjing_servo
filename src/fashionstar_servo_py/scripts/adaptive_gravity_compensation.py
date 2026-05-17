#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自适应重力补偿控制脚本 (动态调整阻尼功率来抵消重力，持续监测角度和电流变化)  )

工作原理:
1. 舵机进入阻尼模式，读取实时角度和电流
2. 计算负载扭矩 = (实际电流 - 空载电流) × Kt
3. 根据负载扭矩，动态调整阻尼功率来抵消重力
4. 使舵机能被轻松推动，同时不会因重力下坠

使用示例:
rosrun fashionstar_servo_py adaptive_gravity_compensation.py
rosrun fashionstar_servo_py adaptive_gravity_compensation.py --id 1  --interval 0.2 --gain 100
rosrun fashionstar_servo_py adaptive_gravity_compensation.py  --gain 150 --idle 0.025
"""
import time
import argparse
import serial
import fashionstar_uart_sdk as uservo

# ==================== 硬件参数配置 ====================
SERVO_PORT_NAME = '/dev/ttyUSB0'  # USB 转 TTL 端口号
SERVO_BAUDRATE = 115200           # 舵机波特率
SERVO_ID = 1                      # 舵机 ID
BASE_DAMPING_POWER = 100          # 基础阻尼功率(mW) - 空载时的阻尼
TORQUE_CONSTANT = 2.45 / 3.0      # 扭矩常数 Kt (Nm/A) - 25KG 系列官网参数估算
IDLE_CURRENT = 0.03               # 空载电流 (A) - 舵机维持位置时的基础待机电流
CONTROL_GAIN = 100                # 控制增益 (mW/Nm) - 每 Nm 负载扭矩增加多少 mW 的阻尼
MAX_DAMPING_POWER = 3000          # 最大阻尼功率(mW) - 安全限制
READ_INTERVAL = 0.2               # 读取间隔(秒) - 越短补偿越快
# ===================================================


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='自适应重力补偿控制: 根据负载扭矩动态调整阻尼功率',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基础用法
  python3 adaptive_gravity_compensation.py 
  
  # 调整控制增益（更快的响应）
  python3 adaptive_gravity_compensation.py  --gain 150
  
  # 调整空载电流估计
  python3 adaptive_gravity_compensation.py  --idle 0.025
  
  # 自定义基础功率和增益
  python3 adaptive_gravity_compensation.py  --base-power 50 --gain 120
        """
    )
    parser.add_argument('--port', '-p', default=SERVO_PORT_NAME, help='串口端口 (默认: {})'.format(SERVO_PORT_NAME))
    parser.add_argument('--baud', '-b', type=int, default=SERVO_BAUDRATE, help='波特率 (默认: {})'.format(SERVO_BAUDRATE))
    parser.add_argument('--id', '-i', type=int, default=SERVO_ID, help='舵机 ID (默认: {})'.format(SERVO_ID))
    parser.add_argument('--base-power', type=int, default=BASE_DAMPING_POWER, help='基础阻尼功率(mW) (默认: {})'.format(BASE_DAMPING_POWER))
    parser.add_argument('--kt', type=float, default=TORQUE_CONSTANT, help='扭矩常数 Kt (Nm/A) (默认: {:.3f})'.format(TORQUE_CONSTANT))
    parser.add_argument('--idle', type=float, default=IDLE_CURRENT, help='空载电流 (A) (默认: {:.3f})'.format(IDLE_CURRENT))
    parser.add_argument('--gain', type=float, default=CONTROL_GAIN, help='控制增益 mW/Nm (默认: {:.1f})'.format(CONTROL_GAIN))
    parser.add_argument('--max-power', type=int, default=MAX_DAMPING_POWER, help='最大阻尼功率(mW) (默认: {})'.format(MAX_DAMPING_POWER))
    parser.add_argument('--interval', type=float, default=READ_INTERVAL, help='读取/补偿间隔(秒) (默认: {})'.format(READ_INTERVAL))
    parser.add_argument('--once', action='store_true', help='只运行一次 (默认为持续补偿模式)')
    return parser.parse_args()


def open_manager(port, baud):
    """打开串口并初始化舵机管理器"""
    uart = serial.Serial(
        port=port,
        baudrate=baud,
        parity=serial.PARITY_NONE,
        stopbits=1,
        bytesize=8,
        timeout=0,
    )
    return uservo.UartServoManager(uart)


def read_servo_angle(control, servo_id):
    """读取舵机角度 (单位: 度)"""
    return control.query_servo_angle(servo_id)


def read_servo_current(control, servo_id):
    """读取舵机电流 (单位: A)"""
    return control.query_current(servo_id)


def calculate_load_torque(current, idle_current, kt):
    """根据电流计算负载扭矩 (单位: Nm)
    
    公式：负载扭矩 = (实际电流 - 空载电流) × Kt
    若结果 < 0 则归零
    """
    net_current = max(0, current - idle_current)
    return net_current * kt


def calculate_compensation_power(load_torque, base_power, gain, max_power):
    """根据负载扭矩计算补偿阻尼功率 (单位: mW)
    
    公式：补偿功率 = 基础功率 + 负载扭矩 × 增益
    
    Args:
        load_torque: 负载扭矩 (Nm)
        base_power: 基础阻尼功率 (mW)
        gain: 控制增益 (mW/Nm)
        max_power: 最大功率限制 (mW)
    
    Returns:
        补偿功率 (mW)，限制在 [0, max_power] 范围内
    """
    power = int(base_power + load_torque * gain)
    return max(0, min(power, max_power))


def main():
    """主程序：进入阻尼模式，实时进行自适应重力补偿"""
    args = parse_args()

    try:
        print('正在打开串口 {} ...'.format(args.port))
        control = open_manager(args.port, args.baud)
        print('串口打开成功！')
    except Exception as e:
        print('串口打开失败！请确认: 1.串口号是否正确 2.是否给了权限 (sudo chmod 777 /dev/ttyUSB0)')
        print('错误信息: {}'.format(e))
        return

    # 初始化阻尼模式
    try:
        print('\n初始化阻尼模式...')
        control.set_damping(args.id, args.base_power)
        print('已切换到阻尼模式: ID={}, 初始功率={}mW'.format(args.id, args.base_power))
        # 等待一下让舵机进入阻尼模式并稳定
        time.sleep(0.5)
    except Exception as e:
        print('切换阻尼模式失败！请检查舵机ID、供电和通信。')
        print('错误信息: {}'.format(e))
        return

    print('\n' + '='*80)
    print('重力补偿参数:')
    print('  空载电流: {:.3f}A'.format(args.idle))
    print('  扭矩常数 Kt: {:.3f} Nm/A'.format(args.kt))
    print('  控制增益: {:.1f} mW/Nm'.format(args.gain))
    print('  最大功率: {} mW'.format(args.max_power))
    print('  读取间隔: {:.2f} s'.format(args.interval))
    print('='*80)
    print('按 Ctrl+C 停止补偿\n')

    def compensate_once():
        """执行一次读取和补偿"""
        try:
            angle = read_servo_angle(control, args.id)
            current = read_servo_current(control, args.id)
        except Exception as e:
            print('读取失败！请检查: 1.舵机是否通电 2.通信线接对没 3.ID是否正确')
            print('错误信息: {}'.format(e))
            return False
        
        # 检查返回值有效性
        if angle is None or current is None:
            print('读取到无效数据 (angle={}, current={})'.format(angle, current))
            return False

        # 计算负载扭矩
        load_torque = calculate_load_torque(current, args.idle, args.kt)
        
        # 计算补偿功率
        comp_power = calculate_compensation_power(load_torque, args.base_power, args.gain, args.max_power)
        
        # 更新阻尼功率（进行补偿）
        try:
            control.set_damping(args.id, comp_power)
        except Exception as e:
            print('更新阻尼功率失败: {}'.format(e))
            return False
        
        # 打印状态
        print('舵机[ID:{}] 角度: {:7.2f}° | 电流: {:.3f}A | 负载扭矩: {:.6f}Nm | 补偿功率: {} mW'.format(
            args.id, angle, current, load_torque, comp_power
        ))
        
        return True

    # 运行模式
    if not args.once:
        print('进入持续补偿模式...')
        try:
            while True:
                if not compensate_once():
                    break
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print('\n\n已停止补偿，恢复基础阻尼功率...')
            try:
                control.set_damping(args.id, args.base_power)
                print('恢复完成')
            except:
                pass
    else:
        print('单次补偿模式：')
        compensate_once()


if __name__ == '__main__':
    main()
