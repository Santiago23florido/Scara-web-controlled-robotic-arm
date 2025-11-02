from machine import Pin, PWM, UART
import utime
from math import acos, atan2, cos, sin, pi

class Motor():
    def __init__(self, pin_num_pwm, pin_num_in1, pin_num_in2, sensorA_pin, sensorB_pin, gear_r, freq=1000):
        self._pwm = PWM(Pin(pin_num_pwm))
        self._pin_in1 = Pin(pin_num_in1, Pin.OUT)
        self._pin_in2 = Pin(pin_num_in2, Pin.OUT)
        self._pwm.freq(freq)
        self.sensorA = Pin(sensorA_pin, Pin.IN, Pin.PULL_UP)
        self.sensorB = Pin(sensorB_pin, Pin.IN, Pin.PULL_UP)
        self.ppr = 16
        self.decoder_number = 4
        self.gear_ratio = gear_r
        self.encoder_count = 0
        self.prevT = 0
        self.posPrev = 0

        # Configuración de interrupciones para flancos de subida y caída
        self.sensorA.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._motorEncoderCallback)
        self.sensorB.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._motorEncoderCallback)

    def set_motor(self, dir, speed):
        if dir == 1:
            self._pin_in1.off()
            self._pin_in2.on()
        elif dir == -1:
            self._pin_in1.on()
            self._pin_in2.off()
        else:
            self._pin_in1.off()
            self._pin_in2.off()
        self._pwm.duty_u16(self.speedToU16(abs(speed)))

    def speedToU16(self, speed):
        return int(speed * 65535 / 100)


    def _motorEncoderCallback(self, pin):
        # Leer el estado actual de ambos sensores
        estadoA = self.sensorA.value()
        estadoB = self.sensorB.value()

        # Detectar el flanco ascendente o descendente
        if pin == self.sensorA:
            if estadoA:  # Rising edge en A
                if estadoB:  # A: Rising, B: HIGH
                    self.encoder_count -= 1  # Movimiento en sentido antihorario
                else:  # A: Rising, B: LOW
                    self.encoder_count += 1  # Movimiento en sentido horario
            else:  # Falling edge en A
                if estadoB:  # A: Falling, B: HIGH
                    self.encoder_count += 1  # Movimiento en sentido horario
                else:  # A: Falling, B: LOW
                    self.encoder_count -= 1  # Movimiento en sentido antihorario

        elif pin == self.sensorB:
            if estadoB:  # Rising edge en B
                if estadoA:  # B: Rising, A: HIGH
                    self.encoder_count += 1  # Movimiento en sentido horario
                else:  # B: Rising, A: LOW
                    self.encoder_count -= 1  # Movimiento en sentido antihorario
            else:  # Falling edge en B
                if estadoA:  # B: Falling, A: HIGH
                    self.encoder_count -= 1  # Movimiento en sentido antihorario
                else:  # B: Falling, A: LOW
                    self.encoder_count += 1  # Movimiento en sentido horario

    def encoder2speed(self):
        currT = utime.ticks_ms()
        deltaT = utime.ticks_diff(currT, self.prevT) * 0.001
        self.prevT = currT
        cuenta_v=0
        for i in range(100):
            cuenta_v+=self.encoder_count
        cuenta_v=cuenta_v/100
        vel = (cuenta_v- self.posPrev) / deltaT
        self.posPrev = self.encoder_count
        vel_rpm_raw = (vel / (self.ppr * self.decoder_number * self.gear_ratio)) * 60
        vel_dgs =(vel / (self.ppr * self.decoder_number * self.gear_ratio)) * 360
        return vel

    def position(self):
        ticks_per_revolution = self.ppr * self.gear_ratio*self.decoder_number
        cuenta_p=0
        for i in range(100):
            cuenta_p+=self.encoder_count
        cuenta_p=cuenta_p/100
        position_degrees = ((cuenta_p / ticks_per_revolution) * 360) * (1)
        position_radians = (position_degrees * 3.14159) / 180
        return cuenta_p
    
class SCARA():
    def __init__(self, motor1, motor2, uart, led, stby,f_carr1,f_carr2,f_carr3,f_carr4,servo_pwm):
        self.motor1 = motor1
        self.motor2 = motor2
        self.uart = uart
        self.led = led
        self.stby = stby
        self.mode = "static"
        self.speed_1 = 0
        self.speed_2 = 0
        self.speed_3 = 0
        self.f_carr1 = f_carr1
        self.f_carr2 = f_carr2
        self.f_carr3 = f_carr3
        self.f_carr4 = f_carr4
        self.servo_pwm = servo_pwm
        self.angle=90
        self.e_1 = [0,0,0]    #Vector de error
        self.u_1 = [0,0] #Vector de Ley de Contr
        self.e_2 = [0,0,0]    #Vector de error
        self.u_2 = [0,0] #Vector de Ley de Contr
        self.e_3 = [0,0,0]    #Vector de error
        self.u_3 = [0,0] #Vector de Ley de Contr
        self.e_4 = [0,0,0]    #Vector de error
        self.u_4 = [0,0] #Vector de Ley de Contr
        self.q0_1=0.4632
        self.q1_1=-0.4361
        self.q2_1=0.0000
        self.level_v1=0
        self.q0_2=0.4632
        self.q1_2=-0.4361
        self.q2_2=0.0001
        self.q0_3=0.577263521288838
        self.q1_3=-0.538736478711162
        self.q2_3=0
        self.q0_4=5.74072727272727
        self.q1_4=-4.901727273
        self.q2_4=0
        self.level_v2=0
        self.level_p1=0
        self.level_p2=0
        self.setpoint_v1=0
        self.setpoint_v2 =0
        self.setpoint_p1=0
        self.setpoint_p2=0

    def static_mode(self):  
        previous_time = 0
        sample_time = 100
        self.speed_1=0
        self.speed_2=0
        while self.mode == "static":
            self.led.on()
            self.stby.on()
            current_time = utime.ticks_ms()
            delta_time = utime.ticks_diff(current_time, previous_time)
            if delta_time > sample_time:
                speed_rpm_1 = self.motor1.encoder2speed()
                speed_rpm_2 = self.motor2.encoder2speed()
                self.led.on()
                previous_time = current_time
                if self.uart.any():  # Si hay datos en el buffer UART
                    message = self.uart.readline().decode('utf-8').strip()
                    if message == "manual":
                        self.mode = "manual"
                    if message == "homme":
                        self.mode = "homme"
                    if message == "control":
                        self.mode = "control"
                    if message == "lcontrol":
                        self.mode = "linear"
                    if message == "circular":
                        self.mode = "circular"
                    if message == "rutina":
                        self.mode = "rutina" 
                self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
                self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))

    def manual_mode(self):
        previous_time = 0
        sample_time = 100
        speed_1_p = 0
        speed_2_p = 0
        speed_3_p=0
        while self.mode == "manual":
            self.led.off()
            self.stby.on()
            current_time = utime.ticks_ms()
            delta_time = utime.ticks_diff(current_time, previous_time)
            if delta_time > sample_time:
                speed_rpm_1 = self.motor1.encoder2speed()
                speed_rpm_2 = self.motor2.encoder2speed()
                self.led.on()
                previous_time = current_time
                if self.uart.any():  # Si hay datos en el buffer UART
                    message = self.uart.readline().decode('utf-8').strip()
                    if message == "static":
                        self.mode = "static"
                    if message == "homme":
                        self.mode ="homme"
                    if message == "control":
                        self.mode ="control"
                    try:
                        self.speed_1, self.speed_2,self.speed_3 = map(int, message.split(","))
                    except ValueError:
                        self.speed_1, self.speed_2,self.speed_3 = speed_1_p, speed_2_p,speed_3_p  # Valor por defecto si falla la conversión
                    speed_1_p, speed_2_p = self.speed_1, self.speed_2
                    self.angle=self.speed_3
                    duty_cycle = int((self.angle / 180 * (0.1 - 0.05) + 0.05) * 65535)
                    self.servo_pwm.duty_u16(duty_cycle)
                    self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
                    self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))
     
    def homme_mode(self):
        self.led.off()
        self.stby.on()

        # --- Motor 1 ---
        # Activar el motor para llegar a fcarr3
        while self.f_carr3.value() != 0:
            self.speed_1 = 20
            self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
        
        # Detener motor 1
        self.motor1.set_motor(0, 0)
        
        # Resetear contadores del encoder
        self.motor1.encoder_count = 0
        self.motor2.encoder_count = 0
        
        # Configurar setpoints
        self.setpoint_p1 = int(-94) * 48 *64*50/ (20*360)
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        
        # Volver al modo homme
        self.mode = "homme"
        
        # --- Motor 2 ---
        # Activar el motor 2 hasta llegar a fcarr1
        while self.f_carr1.value() != 0:
            self.speed_2 = 20
            self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))
        
        # Detener motor 2
        self.motor2.set_motor(0, 0)
        
        # Resetear los contadores de los encoders nuevamente
        self.motor1.encoder_count = 0
        self.motor2.encoder_count = 0
        
        # Configurar nuevos setpoints
        self.setpoint_p1 = 0
        self.setpoint_p2 = int(-98) * 36 / 20  *64*50/360
        
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()

        
        # Finalmente, reiniciar los contadores de los encoders y pasar a modo estático
        self.motor1.encoder_count = 0
        self.motor2.encoder_count = 0
        self.setpoint_p1 = 0
        self.setpoint_p2 = 0
        self.mode="static"

    def control(self):
        self.led.off()
        previous_time = 0
        sample_time = 100
        speed_1_p = 0
        speed_2_p = 0
        speed_3_p=0
        angle_1prev=0
        angle_2prev=0
        while self.mode == "control":
            self.led.off()
            self.stby.on()
            current_time = utime.ticks_ms()
            delta_time = utime.ticks_diff(current_time, previous_time)
            if delta_time > sample_time:
                self.led.on()
                previous_time = current_time
                if self.uart.any():  # Si hay datos en el buffer UART
                    message = self.uart.readline().decode('utf-8').strip()
                    if message == "static":
                        self.mode = "static"
                    if message == "homme":
                        self.mode ="homme"
                    if message == "manual":
                        self.mode ="manual"                        
                    try:
                        angle_1,angle_2,angle_3 = map(int, message.split(","))
                    except ValueError:
                        angle_1,angle_2,angle_3= angle_1_p, angle_2_p,angle_3_p  # Valor por defecto si falla la conversión
                    angle_1_p, angle_2_p,angle_3_p = angle_1, angle_2,angle_3
                    duty_cycle = int((angle_3/ 180 * (0.1 - 0.05) + 0.05) * 65535)
                    self.setpoint_p1 =int(angle_1)*48/20  *64*50/360
                    self.setpoint_p2 =int(angle_2)*36/20  *64*50/360
                    self.servo_pwm.duty_u16(duty_cycle)
                    if self.mode == "control":
                        self.mode = "controllers"
                    self.controllers()
                    utime.sleep_ms(1)
    def linear_mode(self):
        self.led.off()
        self.stby.on()
        self.setpoint_p1 = int(-90) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(-51) * 36 / 20  *64*50/360 
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        self.mode = "linear"
        previous_time = utime.ticks_ms()
        sample_time = 10  # Incrementé el tiempo de muestreo para asegurar movimiento continuo
        count = 0
        r1 = 120.0
        r2 = 147.837
        w1 = [190.0, 190.0, 190.0, 190.0, 190.0, 190.0, 190.0]
        w2 = [0,17.5, 35.0, 52.5, 70.0, 87.5, 105.0]
        
        # Variables de posición y tolerancia
        self.setpoint_p1 = self.level_p1
        self.setpoint_p2 = self.level_p2  # Ajuste a una tolerancia más alta

        while count < len(w1) - 1:
            x = w1[count]
            y = w2[count]
            
            # Cálculo de ángulos
            numerador = x * x + y * y - r1 * r1 - r2 * r2
            denominador = 2 * r1 * r2
            theta1 = acos(numerador / denominador)
            
            # Crear matriz de transformación y su determinante
            A = [
                [r1 + r2 * cos(theta1), -r2 * sin(theta1)],
                [r2 * sin(theta1), r1 + r2 * cos(theta1)]
            ]
            determinante = A[0][0] * A[1][1] - A[0][1] * A[1][0]
            
            if determinante == 0:
                print("Matrix is singular and cannot be inverted.")
                break  # Detener si no se puede calcular
            else:
                A_inv = [
                    [A[1][1] / determinante, -A[0][1] / determinante],
                    [-A[1][0] / determinante, A[0][0] / determinante]
                ]
                vector = [x, y]
                resultado = [
                    A_inv[0][0] * vector[0] + A_inv[0][1] * vector[1],
                    A_inv[1][0] * vector[0] + A_inv[1][1] * vector[1]
                ]
                theta1_tck = -theta1 * 180.0 / pi * 64 * 50 / 360 *48/20
                theta2 = atan2(resultado[1], resultado[0]) * 180.0 / pi * 64 * 50 / 360*36/20
                
            # Actualizar los puntos de ajuste
            self.setpoint_p1 = theta1_tck
            self.setpoint_p2 = theta2
            self.mode ="controllers2"
            self.controllers_2()
            count=count+1
            
        self.setpoint_p1 = int(-72) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(-11) * 36 / 20  *64*50/360
    
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()            
        self.mode = "static"

    def circular_mode(self):
        self.led.off()
        self.stby.on()
        self.setpoint_p1 = int(-42) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(10) * 36 / 20  *64*50/360
                
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        
        self.mode = "circular"
        previous_time = utime.ticks_ms()
        sample_time = 10  # Incrementé el tiempo de muestreo para asegurar movimiento continuo
        count = 0
        r1 = 120.0
        r2 = 147.837
        w1 = [206.0000, 205.5691, 204.2870, 202.1852, 199.3156, 195.7487, 191.5725, 186.8897, 181.8156, 176.4752,171.0000, 165.5248, 160.1844, 155.1103, 150.4275, 146.2513, 142.6844, 139.8148, 137.7130, 136.4309,136.0000]
        w2 = [    141.0000, 146.4752, 151.8156, 156.8897, 161.5725, 165.7487, 169.3156, 172.1852, 174.2870, 175.5691,176.0000, 175.5691, 174.2870, 172.1852, 169.3156, 165.7487, 161.5725, 156.8897, 151.8156, 146.4752,141.0000]
        
        # Variables de posición y tolerancia
        self.setpoint_p1 = self.level_p1
        self.setpoint_p2 = self.level_p2  # Ajuste a una tolerancia más alta

        while count < len(w1) - 1:
            x = w1[count]
            y = w2[count]
            
            # Cálculo de ángulos
            numerador = x * x + y * y - r1 * r1 - r2 * r2
            denominador = 2 * r1 * r2
            theta1 = acos(numerador / denominador)
            
            # Crear matriz de transformación y su determinante
            A = [
                [r1 + r2 * cos(theta1), -r2 * sin(theta1)],
                [r2 * sin(theta1), r1 + r2 * cos(theta1)]
            ]
            determinante = A[0][0] * A[1][1] - A[0][1] * A[1][0]
            
            if determinante == 0:
                print("Matrix is singular and cannot be inverted.")
                break  # Detener si no se puede calcular
            else:
                A_inv = [
                    [A[1][1] / determinante, -A[0][1] / determinante],
                    [-A[1][0] / determinante, A[0][0] / determinante]
                ]
                vector = [x, y]
                resultado = [
                    A_inv[0][0] * vector[0] + A_inv[0][1] * vector[1],
                    A_inv[1][0] * vector[0] + A_inv[1][1] * vector[1]
                ]
                theta1_tck = -theta1 * 180.0 / pi * 64 * 50 / 360 *48/20
                theta2 = atan2(resultado[1], resultado[0]) * 180.0 / pi * 64 * 50 / 360*36/20
                
            # Actualizar los puntos de ajuste
            self.setpoint_p1 = theta1_tck
            self.setpoint_p2 = theta2
            self.mode ="controllers2"
            self.controllers_2()
            count=count+1
            
        self.setpoint_p1 = int(-86) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(-2) * 36 / 20  *64*50/360
                
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        self.mode = "static"
      
    def rut_mode(self):
        self.led.off()
        self.stby.on()
        self.setpoint_p1 = int(-42) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(10) * 36 / 20  *64*50/360
                
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        self.mode="rutina"
        self.setpoint_p1 = int(-90) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(-51) * 36 / 20  *64*50/360 
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        self.mode="rutina"
        self.setpoint_p1 = int(-72) * 48 *64*50/ (20*360)
        self.setpoint_p2 = int(-11) * 36 / 20  *64*50/360
        # Cambiar a modo controllers y ejecutar
        self.mode = "controllers"
        self.controllers()
        self.mode = "homme"
        self.homme_mode()
        self.mode="rutina"
        self.mode="circular"
        self.circular_mode()      
        self.mode = "homme"
        self.homme_mode()
        self.mode="rutina"
        self.mode="circular"
        self.linear_mode()
        self.mode="static"

    def update_past(self,v,kT):
       for i in range(1,kT,1):
          v[i-1]=v[i]
       return v
    def PID_Controller(self,u_c, e_c, q0_c, q1_c, q2_c):
        # Controle PID
        # e[2] = e(k)
        # e[1] = e(k-1)
        # e[0] = e(k-2)
        # u[0] = u(k-1)
        lu_c = u_c[0] + q0_c*e_c[2] + q1_c*e_c[1] + q2_c*e_c[0]; #Ley del controlador PID discreto
        
        # Anti - Windup
        if (lu_c>= 100.0):        
            lu_c= 100.0
        
        if (lu_c <= -100.0):
            lu_c = -100.0
         
        return(lu_c)   
    def controller_1(self):
        self.e_1= self.update_past(self.e_1,len(self.e_1));
        self.e_1[len(self.e_1)-1] = self.setpoint_v1 - self.level_v1
        u_end = self.PID_Controller(self.u_1, self.e_1, self.q0_1, self.q1_1, self.q2_1)  #Max= 100, Min=0
        self.u_1[len(self.u_1)-1] = u_end
        if(u_end<4 and u_end>1 and u_end>0):
            u_end=4
        if(u_end>-4 and u_end<-1 and u_end<0):
            u_end=-4
        self.speed_1= u_end
        self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
    def controller_2(self):
        self.e_2= self.update_past(self.e_2,len(self.e_2));
        self.e_2[len(self.e_2)-1] = self.setpoint_v2 - self.level_v2;
        u_end = self.PID_Controller(self.u_2, self.e_2, self.q0_2, self.q1_2, self.q2_2);  #Max= 100, Min=0
        self.u_2[len(self.u_2)-1] = u_end
        if(u_end<4 and u_end>1 and u_end>0):
            u_end=4
        if(u_end>-4 and u_end<-1 and u_end<0):
            u_end=-4
        self.speed_2= u_end
        self.speed_2= u_end
        self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))
    def controller_3(self):
        self.e_3= self.update_past(self.e_3,len(self.e_3));
        self.e_3[len(self.e_3)-1] = self.setpoint_v1 - self.level_v1
        u_end = self.PID_Controller(self.u_3, self.e_3, self.q0_3, self.q1_3, self.q2_3)  #Max= 100, Min=0
        self.u_3[len(self.u_3)-1] = u_end
        if(u_end<4 and u_end>1 and u_end>0):
            u_end=4
        if(u_end>-4 and u_end<-1 and u_end<0):
            u_end=-4
        self.speed_1= u_end
        self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
    def controller_4(self):
        self.e_4= self.update_past(self.e_4,len(self.e_4));
        self.e_4[len(self.e_4)-1] = self.setpoint_v2 - self.level_v2;
        u_end = self.PID_Controller(self.u_4, self.e_4, self.q0_4, self.q1_4, self.q2_4);  #Max= 100, Min=0
        self.u_4[len(self.u_4)-1] = u_end
        if(u_end<4 and u_end>1 and u_end>0):
            u_end=4
        if(u_end>-4 and u_end<-1 and u_end<0):
            u_end=-4
        self.speed_2= u_end
        self.speed_2= u_end
        self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))
    def controllers(self):
        self.stby.on()
        previous_time=utime.ticks_ms()
        start_time=previous_time
        sample_time=10
        kp_1=20
        kp_2=15
        while self.mode =="controllers":
            self.led.off()
            self.level_p1=self.motor1.position()
            self.level_p2=self.motor2.position()
            current_time = utime.ticks_ms()
            delta_time = utime.ticks_diff(current_time, previous_time)
            if delta_time > sample_time:
                self.previous_time=current_time
                self.led.on()
                self.speed_1=(self.setpoint_p1-self.level_p1)*0.04
                self.speed_2=(self.setpoint_p2-self.level_p2)*0.025
                if((self.setpoint_p1-self.level_p1)<400 and (self.setpoint_p1-self.level_p1)>-400):
                    self.speed_1=(self.setpoint_p1-self.level_p1)*0.05
                    if((self.setpoint_p1-self.level_p1)<200 and (self.setpoint_p1-self.level_p1)>-200):
                        self.speed_1=(self.setpoint_p1-self.level_p1)*0.06
                        if((self.setpoint_p1-self.level_p1)<100 and (self.setpoint_p1-self.level_p1)>-100):
                            self.speed_1=(self.setpoint_p1-self.level_p1)*0.2
                            if((self.setpoint_p1-self.level_p1)<50 and (self.setpoint_p1-self.level_p1)>-50):
                                self.speed_1=(self.setpoint_p1-self.level_p1)*0.4
                if((self.setpoint_p2-self.level_p2)<700 and (self.setpoint_p2-self.level_p2)>-700):
                    self.speed_2=(self.setpoint_p2-self.level_p2)*0.08
                    if((self.setpoint_p2-self.level_p2)<200 and (self.setpoint_p2-self.level_p2)>-200):
                        self.speed_2=(self.setpoint_p2-self.level_p2)*0.1
                        if((self.setpoint_p2-self.level_p2)<100 and (self.setpoint_p2-self.level_p2)>-100):
                            self.speed_2=(self.setpoint_p2-self.level_p2)*0.2
                            if((self.setpoint_p2-self.level_p2)<50 and (self.setpoint_p2-self.level_p2)>-50):
                                self.speed_2=(self.setpoint_p2-self.level_p2)*0.25
                self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
                self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))
#                 self.setpoint_v1=(self.setpoint_p1-self.level_p1)*20
#                 self.setpoint_v2=(self.setpoint_p2-self.level_p2)*10
#                 if((self.setpoint_p1-self.level_p1)<70 and (self.setpoint_p1-self.level_p1)>-70):
#                     self.setpoint_v1=(self.setpoint_p1-self.level_p1)*12
#                     if((self.setpoint_p1-self.level_p1)<40 and (self.setpoint_p1-self.level_p1)>-40):
#                         self.setpoint_v1=(self.setpoint_p1-self.level_p1)*30
#                         if((self.setpoint_p1-self.level_p1)<25 and (self.setpoint_p1-self.level_p1)>-25):
#                             self.setpoint_v1=(self.setpoint_p1-self.level_p1)*40
#                             if((self.setpoint_p1-self.level_p1)<10 and (self.setpoint_p1-self.level_p1)>-10):
#                                 self.setpoint_v1=(self.setpoint_p1-self.level_p1)*50
#                                 
#                 if((self.setpoint_p2-self.level_p2)<70 and (self.setpoint_p2-self.level_p2)>-70):
#                     self.setpoint_v2=(self.setpoint_p2-self.level_p2)*20
#                     if((self.setpoint_p2-self.level_p2)<40 and (self.setpoint_p2-self.level_p2)>-40):
#                         self.setpoint_v2=(self.setpoint_p2-self.level_p2)*40
#                         if((self.setpoint_p2-self.level_p2)<25 and (self.setpoint_p2-self.level_p2)>-25):
#                             self.setpoint_v2=(self.setpoint_p2-self.level_p2)*50
#                             if((self.setpoint_p2-self.level_p2)<10 and (self.setpoint_p2-self.level_p2)>-10):
#                                 self.setpoint_v2=(self.setpoint_p2-self.level_p2)*55
#                         self.setpoint_v1=(self.setpoint_p1-self.level_p1)*kp_1
#                 if((self.setpoint_p2-self.level_p2)<300 and (self.setpoint_p2-self.level_p2)>-300):
#                     self.q1_2=--5.6727727273
#                     if((self.setpoint_p2-self.level_p2)<70 and (self.setpoint_p2-self.level_p2)>-70):
#                         self.q1_2=-5.6
#                         if((self.setpoint_p2-self.level_p2)<40 and (self.setpoint_p2-self.level_p2)>-40):
#                             self.q1_2=-5.5
#                             if((self.setpoint_p2-self.level_p2)<30 and (self.setpoint_p2-self.level_p2)>-30):
#                                 self.q1_2=-5.4
#                                 if((self.setpoint_p2-self.level_p2)<20 and (self.setpoint_p2-self.level_p2)>-20):
#                                     self.q1_2=-5.3
#                             if((self.setpoint_p2-self.level_p2)<0.5 and (self.setpoint_p2-self.level_p2)>-0.5):
# #                                 self.q1_2= -5.672727273   
#                 self.controller_1()
#                 self.controller_2()
                if (utime.ticks_ms()-start_time > 3000):
                    self.mode = "control"
                    break
    #         setpoint = 0
    def controllers_2(self):
        self.stby.on()
        previous_time=utime.ticks_ms()
        start_time=previous_time
        sample_time=10
        oc=0
        while self.mode =="controllers2":
            self.led.off()
            self.level_p1=self.motor1.position()
            self.level_p2=self.motor2.position()
            current_time = utime.ticks_ms()
            delta_time = utime.ticks_diff(current_time, previous_time)
            if delta_time > sample_time:
                self.previous_time=current_time
                self.led.on()
                self.speed_1=(self.setpoint_p1-self.level_p1)*0.04
                self.speed_2=(self.setpoint_p2-self.level_p2)*0.025
                if((self.setpoint_p1-self.level_p1)<400 and (self.setpoint_p1-self.level_p1)>-400):
                    self.speed_1=(self.setpoint_p1-self.level_p1)*0.05
                    if((self.setpoint_p1-self.level_p1)<200 and (self.setpoint_p1-self.level_p1)>-200):
                        self.speed_1=(self.setpoint_p1-self.level_p1)*0.06
                        if((self.setpoint_p1-self.level_p1)<100 and (self.setpoint_p1-self.level_p1)>-100):
                            self.speed_1=(self.setpoint_p1-self.level_p1)*0.5
                            if((self.setpoint_p1-self.level_p1)<50 and (self.setpoint_p1-self.level_p1)>-50):
                                self.speed_1=(self.setpoint_p1-self.level_p1)*1
                if((self.setpoint_p2-self.level_p2)<700 and (self.setpoint_p2-self.level_p2)>-700):
                    self.speed_2=(self.setpoint_p2-self.level_p2)*0.08
                    if((self.setpoint_p2-self.level_p2)<200 and (self.setpoint_p2-self.level_p2)>-200):
                        self.speed_2=(self.setpoint_p2-self.level_p2)*0.1
                        if((self.setpoint_p2-self.level_p2)<100 and (self.setpoint_p2-self.level_p2)>-100):
                            self.speed_2=(self.setpoint_p2-self.level_p2)*0.2
                            if((self.setpoint_p2-self.level_p2)<50 and (self.setpoint_p2-self.level_p2)>-50):
                                self.speed_2=(self.setpoint_p2-self.level_p2)*0.25
                self.motor1.set_motor(1 if self.speed_1 >= 0 else -1, abs(self.speed_1))
                self.motor2.set_motor(1 if self.speed_2 >= 0 else -1, abs(self.speed_2))
                if (abs(self.setpoint_p1-self.level_p1)<150 and (abs(self.setpoint_p2-self.level_p2)<150)):
                    self.mode="linear"
                    break
led = Pin(25, Pin.OUT)
pin_pwm, pin_in1, pin_in2, sensorA_pin, sensorB_pin, freq = 9, 10, 11, 3, 2, 1000
stby = Pin(12, Pin.OUT)
f_carr1=Pin(19, Pin.IN,Pin.PULL_UP)
f_carr2=Pin(20, Pin.IN,Pin.PULL_UP)
f_carr3=Pin(21, Pin.IN,Pin.PULL_UP)
f_carr4=Pin(18, Pin.IN,Pin.PULL_UP)

pin_pwm_2, pin_in1_2, pin_in2_2, sensorA_pin_2, sensorB_pin_2 = 15, 13, 14, 5, 4
servo_pin = Pin(22, Pin.OUT)
servo_pwm = PWM(servo_pin)
# Configurar la frecuencia de PWM en 50 Hz (20 ms de período)
servo_pwm.freq(50)
angle=90


uart = UART(0, baudrate=9600, tx=Pin(0), rx=Pin(1))

motor1 = Motor(pin_pwm, pin_in1, pin_in2, sensorA_pin, sensorB_pin,50,freq)
motor2 = Motor(pin_pwm_2, pin_in1_2, pin_in2_2, sensorA_pin_2, sensorB_pin_2,50,freq)
robot = SCARA(motor1, motor2, uart, led, stby,f_carr1,f_carr2,f_carr3,f_carr4,servo_pwm)         
# Variables para control del filtro de Kalman
Q = 0.001  # Proceso de ruido de la covarianza
R = 0.1    # Ruido de la medición de covarianza
x_hat = 0  # Estado inicial estimado
P = 1      # Estimación de error inicial
K = 0      # Ganancia de Kalman

def kalman_filter(z):
    global x_hat, P, K
    # Predicción
    x_hat_minus = x_hat
    P_minus = P + Q

    # Medición
    K = P_minus / (P_minus + R)
    x_hat = x_hat_minus + K * (z - x_hat_minus)
    P = (1 - K) * P_minus

    return x_hat

def main():

    while True:
        if robot.mode == "static":
            robot.static_mode()
        elif robot.mode == "manual":
            robot.manual_mode()
        elif robot.mode == "homme":
            robot.homme_mode()
        elif robot.mode == "control":
            robot.control()
        elif robot.mode == "linear":
            robot.linear_mode()
        elif robot.mode == "circular":
            robot.circular_mode()
        elif robot.mode == "rutina":
            robot.rut_mode()
        utime.sleep_ms(1)

if __name__ == '__main__':
    main()

