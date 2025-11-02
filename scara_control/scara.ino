#include <SoftwareSerial.h>
#include <math.h>

SoftwareSerial mySerial(10, 11); // RX, TX
const float r1 = 120;       // Longitud del primer brazo
const float r2 = 147.836;   // Longitud del segundo brazo

int speed_1 = 50;  // Velocidad inicial 1
int speed_2 = 25;  // Velocidad inicial 2
int speed_3 = 0;   // Velocidad inicial 3

enum State {
  STATIC,
  MANUAL,
  HOMME,
  CONTROL,
  LINEAR,
  LIN,
  CIRCULAR,
  RUTINA,
};

State currentState = STATIC; // Estado inicial

void setup() {
  Serial.begin(9600);
  mySerial.begin(9600);
  Serial.println("Modos disponibles: manual, static, homme, control, linear");
  Serial.println("Modo inicial: static");
  Serial.println("Introduce las velocidades en el formato: speed_1,speed_2,speed_3");
}

void loop() {
  String input;

  switch (currentState) {
    case STATIC:
      if (Serial.available() > 0) {
        input = Serial.readStringUntil('\n');
        input.trim();
        
        if (input.equalsIgnoreCase("manual")) {
          currentState = MANUAL;
          Serial.println("Modo cambiado a manual");
          mySerial.print("manual");
          delay(100);
        } else if (input.equalsIgnoreCase("homme")) {
          currentState = HOMME;
          Serial.println("Modo cambiado a homme");
          mySerial.print("homme");
          delay(100);
        } else if (input.equalsIgnoreCase("control")) {
          currentState = CONTROL;
          Serial.println("Modo cambiado a control");
          mySerial.print("control");
          delay(100);
        } else if (input.equalsIgnoreCase("linear")) {
          currentState = LINEAR;
          Serial.println("Modo cambiado a linear(control)");
          mySerial.print("control");
          delay(100);
        }else if (input.equalsIgnoreCase("linear2")) {
          currentState = LIN;
          Serial.println("Modo cambiado a linear2(control_speed)");
          mySerial.print("lcontrol");
          delay(100);
        }else if (input.equalsIgnoreCase("circular")) {
          currentState = CIRCULAR;
          Serial.println("Modo cambiado a circular(control_speed)");
          mySerial.print("circular");
          delay(100);
        }
        else if (input.equalsIgnoreCase("rutina")) {
          currentState = RUTINA;
          Serial.println("Modo cambiado a rutina");
          mySerial.print("rutina");
          delay(100);
        }
      }
      break;

    case MANUAL:
      if (Serial.available() > 0) {
        input = Serial.readStringUntil('\n');
        input.trim();

        if (input.equalsIgnoreCase("static")) {
          currentState = STATIC;
          Serial.println("Modo cambiado a estático");
          mySerial.print("static");
          delay(100);
        } else {
          parseSpeeds(input);
        }
      }
      break;

    case HOMME:
      if (Serial.available() > 0) {
        input = Serial.readStringUntil('\n');
        input.trim();

        if (input.equalsIgnoreCase("static")) {
          currentState = STATIC;
          Serial.println("Modo cambiado a estático");
          mySerial.print("static");
          delay(100);
        }
      }
      break;


    case LIN :
      if (Serial.available() > 0) {
        input = Serial.readStringUntil('\n');
        input.trim();

        if (input.equalsIgnoreCase("static")) {
          currentState = STATIC;
          Serial.println("Modo cambiado a estático");
          mySerial.print("static");
          delay(100);
        }
      }
      break;

    case CIRCULAR :
      if (Serial.available() > 0) {
        input = Serial.readStringUntil('\n');
        input.trim();

        if (input.equalsIgnoreCase("static")) {
          currentState = STATIC;
          Serial.println("Modo cambiado a estático");
          mySerial.print("static");
          delay(100);
        }
      }
      break;
    case RUTINA :
      if (Serial.available() > 0) {
        input = Serial.readStringUntil('\n');
        input.trim();

        if (input.equalsIgnoreCase("static")) {
          currentState = STATIC;
          Serial.println("Modo cambiado a estático");
          mySerial.print("static");
          delay(100);
        }
      }
      break;
    case CONTROL:
        if (Serial.available() > 0) {
            input = Serial.readStringUntil('\n');
            input.trim(); // Eliminar espacios en blanco al inicio y final
           
            if (input.equalsIgnoreCase("static")) {
              // Cambiar al modo estático
              currentState = STATIC;
              Serial.println("Modo cambiado a estático");
              mySerial.print("static");
              delay(100); // Esperar un poco para asegurarse de que el cambio de modo se registre
            } else if(input.equalsIgnoreCase("homme")){
              currentState = HOMME;
              Serial.println("Modo cambiado a homme");
              mySerial.print("homme");
              delay(100);
            }
            else if(input.equalsIgnoreCase("manual")){
              currentState = MANUAL;
              Serial.println("Modo cambiado a manual");
              mySerial.print("manual");
              delay(100);
            }
            else{
              int firstCommaIndex = input.indexOf(',');
              int secondCommaIndex = input.indexOf(',', firstCommaIndex + 1);

              if (firstCommaIndex != -1 && secondCommaIndex != -1) {
                String speed1Str = input.substring(0, firstCommaIndex);
                String speed2Str = input.substring(firstCommaIndex + 1, secondCommaIndex);
                String speed3Str = input.substring(secondCommaIndex + 1);

                // Convertir las cadenas a enteros
                speed_1 = speed1Str.toFloat();
                speed_2 = speed2Str.toFloat();
                speed_3 = speed3Str.toInt();
                float x = speed_1; // Lee el primer número (x)
                float y = speed_2; // Lee el segundo número (y)
                int  side=0;
                // Calcular el numerador y denominador para theta1
                float numerador = x*x + y*y - r1 * r1 - r2 * r2;
                float denominador = 2 * r1 * r2;
                // Calcular theta1
                float theta1 = acos(numerador / denominador);
               
                // Crear la matriz de transformación A
                float A[2][2];
                A[0][0] = r1 + r2 * cos(theta1);
                A[0][1] = -r2 * sin(theta1);
                A[1][0] = r2 * sin(theta1);
                A[1][1] = r1 + r2 * cos(theta1);
                float determinante = A[0][0] * A[1][1] - A[0][1] * A[1][0];
                // Asegurarse de que el determinante no sea cero antes de proceder
                if (determinante == 0) {
                  Serial.println("Matrix is singular and cannot be inverted.");
                  return; // Salir si la matriz es singular
                }
                // Calcular la inversa de la matriz A
                float A_inv[2][2];
                A_inv[0][0] = A[1][1] / determinante;
                A_inv[0][1] = -A[0][1] / determinante;
                A_inv[1][0] = -A[1][0] / determinante;
                A_inv[1][1] = A[0][0] / determinante;
                // Vector para los valores de entrada
                float vector[2] = {x, y};

                // Multiplicación de matrices para obtener el resultado
                float resultado[2];
                resultado[0] = A_inv[0][0] * vector[0] + A_inv[0][1] * vector[1];
                resultado[1] = A_inv[1][0] * vector[0] + A_inv[1][1] * vector[1];
                int theta1_degrees = -theta1 * 180.0 / PI;
                int theta2 = atan2(resultado[1], resultado[0]) * 180.0 / PI;
                if(theta2> 90){
                  theta1=-theta1;
                // Crear la matriz de transformación A
                  A[2][2];
                  A[0][0] = r1 + r2 * cos(theta1);
                  A[0][1] = -r2 * sin(theta1);
                  A[1][0] = r2 * sin(theta1);
                  A[1][1] = r1 + r2 * cos(theta1);
                  determinante = A[0][0] * A[1][1] - A[0][1] * A[1][0];
                  // Asegurarse de que el determinante no sea cero antes de proceder
                  if (determinante == 0) {
                    Serial.println("Matrix is singular and cannot be inverted.");
                    return; // Salir si la matriz es singular
                  }
                  // Calcular la inversa de la matriz A
                  A_inv[2][2];
                  A_inv[0][0] = A[1][1] / determinante;
                  A_inv[0][1] = -A[0][1] / determinante;
                  A_inv[1][0] = -A[1][0] / determinante;
                  A_inv[1][1] = A[0][0] / determinante;
                  // Vector para los valores de entrada
                  

                  // Multiplicación de matrices para obtener el resultado
                  resultado[2];
                  resultado[0] = A_inv[0][0] * vector[0] + A_inv[0][1] * vector[1];
                  resultado[1] = A_inv[1][0] * vector[0] + A_inv[1][1] * vector[1];
                  theta1_degrees = -theta1 * 180.0 / PI;
                  theta2 = atan2(resultado[1], resultado[0]) * 180.0 / PI;
                }
                Serial.print("angulo_1: ");
                Serial.println(theta1_degrees);
                Serial.print("angulo_2: ");
                Serial.println(theta2);
                Serial.print("angulo_3: ");
                Serial.println(speed_3);

                // Enviar las velocidades al puerto serial
                mySerial.print(theta1_degrees);
                mySerial.print(",");
                mySerial.print(theta2);
                mySerial.print(",");
                mySerial.println(speed_3);
              } else {
                Serial.println("Formato de entrada incorrecto. Usa speed_1,speed_2");
              }
            }
        }
      break;

    case LINEAR:
      float wpx[] = {190.0, 190.0, 190.0, 190.0, 190.0, 190.0, 190.0,190.0,190.0};
      float wpy[] = {0, 17.5, 35.0, 52.5, 70.0, 87.5, 105.0, 122.5, 140.0};
      int wpz[] = {0, 0, 0, 0, 0, 0, 0, 0, 0};

      for (int i = 0; i < 9; i++) {
        if (currentState == STATIC) break; // Detener si el modo cambia a estático
        delay(3000); 
        calculateAngles(wpx[i], wpy[i], wpz[i]);
        delay(2000); // Ajusta el tiempo entre puntos de la trayectoria
      }
      // Salir del modo LINEAR inmediatamente después de completar el vector
      currentState = STATIC;
      Serial.println("Trayectoria LINEAR completada. Volviendo a modo STATIC.");
      mySerial.print("static");
      delay(100);
      break;


  }
}

void parseSpeeds(String input) {
  int firstCommaIndex = input.indexOf(',');
  int secondCommaIndex = input.indexOf(',', firstCommaIndex + 1);

  if (firstCommaIndex != -1 && secondCommaIndex != -1) {
    String speed1Str = input.substring(0, firstCommaIndex);
    String speed2Str = input.substring(firstCommaIndex + 1, secondCommaIndex);
    String speed3Str = input.substring(secondCommaIndex + 1);

    speed_1 = speed1Str.toInt();
    speed_2 = speed2Str.toInt();
    speed_3 = speed3Str.toInt();

    Serial.print("Velocidad 1: ");
    Serial.println(speed_1);
    Serial.print("Velocidad 2: ");
    Serial.println(speed_2);
    Serial.print("Velocidad 3: ");
    Serial.println(speed_3);

    mySerial.print(speed_1);
    mySerial.print(",");
    mySerial.print(speed_2);
    mySerial.print(",");
    mySerial.println(speed_3);
    delay(100);
  } else {
    Serial.println("Formato de entrada incorrecto. Usa speed_1,speed_2,speed_3");
  }
}

void calculateAngles(float x, float y, int z) {
  float numerador = x * x + y * y - r1 * r1 - r2 * r2;
  float denominador = 2 * r1 * r2;
  float theta1 = acos(numerador / denominador);

  float A[2][2] = {{r1 + r2 * cos(theta1), -r2 * sin(theta1)}, {r2 * sin(theta1), r1 + r2 * cos(theta1)}};
  float determinante = A[0][0] * A[1][1] - A[0][1] * A[1][0];

  if (determinante == 0) {
    Serial.println("Matrix is singular and cannot be inverted.");
    return;
  }

  float A_inv[2][2] = {{A[1][1] / determinante, -A[0][1] / determinante}, {-A[1][0] / determinante, A[0][0] / determinante}};
  float vector[2] = {x, y};

  float resultado[2];
  resultado[0] = A_inv[0][0] * vector[0] + A_inv[0][1] * vector[1];
  resultado[1] = A_inv[1][0] * vector[0] + A_inv[1][1] * vector[1];

  int theta1_degrees = -theta1 * 180.0 / PI;
  int theta2 = atan2(resultado[1], resultado[0]) * 180.0 / PI;

  Serial.print("Angulo 1: ");
  Serial.println(theta1_degrees);
  Serial.print("Angulo 2: ");
  Serial.println(theta2);
  Serial.print("Angulo 3: ");
  Serial.println(z);

  mySerial.print(theta1_degrees);
  mySerial.print(",");
  mySerial.print(theta2);
  mySerial.print(",");
  mySerial.println(z);
  delay(100);
}
