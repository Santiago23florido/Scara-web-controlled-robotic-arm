// server.js

const express = require('express');
const http = require('http');
const cors = require('cors');
const socketIo = require('socket.io');
const path = require('path');
const { SerialPort } = require('serialport'); // Asegúrate de tener serialport@10 instalado
const { ReadlineParser } = require('@serialport/parser-readline'); // Importa el parser correcto
const bodyParser = require('body-parser');

const app = express();
const PORT = 3000;

// Variables globales para manejar el puerto serial y el estado
let serialPortInstance = null;
let latestValue = null;
let currentMode = null; // Variable para almacenar el modo actual

// Configura el middleware
app.use(cors());
app.use(bodyParser.json());
app.use(express.static(path.join(__dirname, 'public'))); // Asegúrate de que el frontend está en la carpeta 'public'

// Configura el servidor de Socket.io
const server = http.createServer(app);
const io = socketIo(server, {
    cors: {
        origin: "*", // Puedes especificar el origen de tu frontend aquí
        methods: ["GET", "POST"]
    }
});

// Manejo de conexiones de Socket.IO
io.on('connection', (socket) => {
    console.log('Nuevo cliente conectado');

    // Enviar el valor al cliente cada segundo
    const intervalId = setInterval(() => {
        if (latestValue !== null) {
            socket.emit('serial-message', latestValue);
        }
    }, 1000);

    // Manejar la desconexión del cliente
    socket.on('disconnect', () => {
        console.log('Cliente desconectado');
        clearInterval(intervalId);
    });
});

/**
 * Ruta: POST /start-serial
 * Descripción: Inicia la comunicación serial con el Arduino.
 */
app.post('/start-serial', (req, res) => {
    if (serialPortInstance && serialPortInstance.isOpen) {
        return res.status(400).send('La comunicación serial ya está abierta.');
    }

    // Configuración del puerto serial
    serialPortInstance = new SerialPort({
        path: 'COM6', // Cambia esto al puerto serial correcto en tu sistema
        baudRate: 9600,
        autoOpen: false
    });

    // Configura un parser para leer líneas completas
    const parser = serialPortInstance.pipe(new ReadlineParser({ delimiter: '\n' }));

    // Listener para datos entrantes desde el Arduino
    parser.on('data', (data) => {
        const value = data.toString().trim();
        console.log('Datos recibidos del Arduino:', value);
        latestValue = value;
        io.emit('serial-message', value); // Envía el mensaje al frontend
    });

    // Listener para errores en el puerto serial
    serialPortInstance.on('error', (err) => {
        console.error('Error en el puerto serial:', err.message);
        io.emit('serial-message', `Error en el puerto serial: ${err.message}`);
    });

    // Listener para el cierre del puerto serial
    serialPortInstance.on('close', () => {
        console.log('Puerto serial cerrado');
        io.emit('serial-message', 'Puerto serial cerrado');
    });

    // Abre el puerto serial
    serialPortInstance.open((err) => {
        if (err) {
            console.error('Error al abrir el puerto serial:', err.message);
            return res.status(500).send('Error al abrir el puerto serial');
        }
        res.send('Comunicación serial iniciada');
    });
});

/**
 * Ruta: POST /stop-serial
 * Descripción: Detiene la comunicación serial con el Arduino.
 */
app.post('/stop-serial', (req, res) => {
    if (serialPortInstance && serialPortInstance.isOpen) {
        serialPortInstance.close((err) => {
            if (err) {
                console.error('Error al cerrar el puerto serial:', err.message);
                return res.status(500).send('Error al cerrar el puerto serial');
            }
            serialPortInstance = null;
            res.send('Comunicación serial detenida');
        });
    } else {
        res.send('Comunicación serial ya está detenida');
    }
});

/**
 * Ruta: POST /send-mode
 * Descripción: Envía el modo de operación al Arduino.
 */
app.post('/send-mode', (req, res) => {
    const { mode } = req.body;
    let command;

    // Determina el comando basado en el modo recibido
    switch (mode) {
        case 'static':
            command = 'static\n';
            currentMode = 'static';
            break;
        case 'manual':
            command = 'manual\n';
            currentMode = 'manual';
            break;
        case 'control':
            command = 'control\n';
            currentMode = 'control';
            break;
        case 'homme':
            command = 'homme\n';
            currentMode = 'homme';
            break;
        case 'linear2':
            command = 'linear2\n';
            currentMode = 'linear2';
            break;    
        case 'circular':
            command = 'circular\n';
            currentMode = 'circular';
            break; 
        case 'rutina':
            command = 'rutina\n';
            currentMode = 'rutina';
            break;      
        default:
            return res.status(400).send('Modo desconocido');
    }

    if (serialPortInstance && serialPortInstance.isOpen) {
        serialPortInstance.write(command, (err) => {
            if (err) {
                console.error('Error al enviar modo al puerto serial:', err.message);
                return res.status(500).send('Error al enviar modo al puerto serial');
            }
            io.emit('serial-message', `Modo seleccionado: ${mode}`); // Envía el modo al frontend
            res.send(`Modo "${mode}" enviado al puerto serie`);
        });
    } else {
        res.status(400).send('Comunicación serial no está iniciada');
    }
});

/**
 * Ruta: POST /send-value
 * Descripción: Envía valores al Arduino según el modo de operación actual.
 */
app.post('/send-value', (req, res) => {
    const { value } = req.body;

    if (currentMode === 'manual' || currentMode === 'control') {
        // Validar el formato de 'value' según el modo
        if (currentMode === 'manual') {
            // En modo manual, se espera "motor1Speed,motor2Speed,servo"
            const [motor1Speed, motor2Speed, servo] = value.split(',');

            // Validación de valores
            const motor1 = parseInt(motor1Speed, 10);
            const motor2 = parseInt(motor2Speed, 10);
            const servoValue = parseInt(servo, 10);

            if (
                isNaN(motor1) || motor1 < -255 || motor1 > 255 ||
                isNaN(motor2) || motor2 < -255 || motor2 > 255 ||
                isNaN(servoValue) || servoValue < 0 || servoValue > 180
            ) {
                return res.status(400).send('Valores no válidos para el modo manual');
            }
        } else if (currentMode === 'control') {
            // En modo control, se espera "x,y,config3"
            const [x, y, config3] = value.split(',');

            // Validación de valores
            const coordX = parseInt(x, 10);
            const coordY = parseInt(y, 10);
            const config3Val = parseInt(config3, 10);

            if (
                isNaN(coordX) || coordX < -300 || coordX > 300 ||
                isNaN(coordY) || coordY < -300 || coordY > 300 ||
                isNaN(config3Val) || config3Val < 0 || config3Val > 180
            ) {
                return res.status(400).send('Valores no válidos para el modo control');
            }
        }

        // Enviar el comando al Arduino
        const command = `${value}\n`; // Asegura que el comando termine con un salto de línea

        serialPortInstance.write(command, (err) => {
            if (err) {
                console.error('Error al enviar valor al puerto serial:', err.message);
                return res.status(500).send('Error al enviar valor al puerto serial');
            }
            latestValue = value; // Actualiza el valor para ser enviado al frontend cada segundo
            io.emit('serial-message', `Valores enviados: ${value}`); // Envía el valor exacto al frontend
            res.send('Valores enviados al puerto serie');
        });
    } else {
        res.status(400).send('Modo no soportado o comunicación serial no está iniciada');
    }
});

/**
 * Ruta: POST /send-command
 * Descripción: Envía comandos específicos para los motores (Solo en modo manual).
 */
app.post('/send-command', (req, res) => {
    if (currentMode !== 'manual') {
        return res.status(400).send('Los comandos solo están permitidos en modo manual');
    }

    const { direction, pressed } = req.body;
    let command;
    let servoValue = 0;

    // Obtener la posición actual del servo desde latestValue
    if (latestValue) {
        const parts = latestValue.split(',');
        if (parts.length === 3) {
            servoValue = parseInt(parts[2], 10) || 0;
        }
    }

    if (pressed) {
        // Determina el comando basado en la dirección recibida
        switch (direction) {
            case 'right':
                command = `${savedSpeed1},0,${servoValue}\n`; // Comando para mover a la derecha
                break;
            case 'left':
                command = `-${savedSpeed1},0,${servoValue}\n`; // Comando para mover a la izquierda
                break;
            case 'up':
                command = `0,${savedSpeed2},${servoValue}\n`; // Comando para mover hacia arriba
                break;
            case 'down':
                command = `0,-${savedSpeed2},${servoValue}\n`; // Comando para mover hacia abajo
                break;
            default:
                return res.status(400).send('Dirección desconocida');
        }
    } else {
        command = `0,0,${servoValue}\n`; // Comando para detener los motores cuando el botón no esté presionado
    }

    if (serialPortInstance) {
        serialPortInstance.write(command, (err) => {
            if (err) {
                return res.status(500).send('Error al enviar comando al puerto serie');
            }
            io.emit('serial-message', `Comando enviado: ${command.trim()}`); // Envía el comando exacto al frontend
            res.send('Comando enviado al puerto serie');
        });
    } else {
        res.status(400).send('Comunicación serial no está iniciada');
    }
});

// Variables para almacenar las velocidades guardadas (declaradas aquí para acceder en /send-command)
let savedSpeed1 = 0;
let savedSpeed2 = 0;

// Inicia el servidor
server.listen(PORT, () => {
    console.log(`Servidor corriendo en http://localhost:${PORT}`);
});
