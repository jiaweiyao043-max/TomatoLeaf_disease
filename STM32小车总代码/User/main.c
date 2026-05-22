#include "stm32f10x.h"                  // Device header
#include "Delay.h"
#include "LED.h"
#include "TIM3_PWM.h"
#include "MOTOR.h"
#include "OLED.h"
#include "USART1.h"
#include "Servo.h"
#include "HCSR04.h"
#include "mycontrol.h"
#include "Trace.h"
#define CMD_STOP     ' '      // 绌烘牸鍋滄
#define CMD_FORWARD  'w'      // w鍓嶈繘
#define CMD_BACKWARD 's'      // s鍚庨��  
#define CMD_LEFT     'a'      // a宸﹁浆
#define CMD_RIGHT    'd'      // d鍙宠浆

extern u8 RxData;
uint16_t HCSR04_Distance=0;  //超声波测到的距离


/**** main 主函数代码 ***

*** 作者：陈加油嗯 ***

***关注微信公众号学习更多单片机知识：微信搜索“陈加油嗯” ***

*/
int main(void)
{
	NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);

	TIM3_PWM_Init(7199,1);   //定时器PWM模式初始化(5KHZ)，用于控制L298N电机调速
	MOTOR_GPIO_Init();       //接L298N引脚IN1到IN4，控制电机正反转
	LED_Init();              //LED灯初始化	
	USART1_Init(115200); //初始化串口1，接JDY-31蓝牙模块
	myServo_Init(1999,719);        //定时器2，产生PWM波，周期20ms，50HZ，控制舵机
	Servo_SetAngle(90);  //初始化舵机的角度，转到90°（正对前方）
	HCSR04_Init();      //HC-SR04超声波模块初始化
	Trace_Init();      //循迹初始化
	
 
	while(1)
	{
		switch(RxData)
		{
			case CMD_STOP:
				Set_Car_Speed(0,0); //停车
				HCSR04_Distance = HCSR04_GetValue();    //单位厘米
				break;
			case CMD_FORWARD:
				Set_Car_Speed(4500,4500); //直行
				break;
			case CMD_BACKWARD:
				Set_Car_Speed(-4500,-4500); //后退
				break;
			case CMD_LEFT:
				Set_Car_Speed(-3200,4500); //左转
				break;
			case CMD_RIGHT:
				Set_Car_Speed(4500,-3200); //右转
				break;
			
		}	
		
	}
}

