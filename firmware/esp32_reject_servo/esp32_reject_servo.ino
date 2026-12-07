/*
 * Vision Quality Inspection — ESP32 / Arduino Reject Servo Firmware
 * Serial protocol (115200 baud):
 *   PING        -> PONG
 *   REJ:<id>    -> pulses ejector servo and replies ACK:<id>
 */

#include <Arduino.h>
#include <ESP32Servo.h>

static const int SERVO_PIN = 18;
static const int LED_NOK_PIN = 2;
static const int REST_ANGLE = 15;
static const int PUSH_ANGLE = 95;
static const unsigned long PUSH_DURATION_MS = 220;

Servo ejectorServo;

void setup() {
    Serial.begin(115200);
    pinMode(LED_NOK_PIN, OUTPUT);
    digitalWrite(LED_NOK_PIN, LOW);
    ejectorServo.attach(SERVO_PIN);
    ejectorServo.write(REST_ANGLE);
}

void loop() {
    if (!Serial.available()) {
        return;
    }

    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "PING") {
        Serial.println("PONG");
        return;
    }

    if (cmd.startsWith("REJ:")) {
        String partId = cmd.substring(4);
        digitalWrite(LED_NOK_PIN, HIGH);
        ejectorServo.write(PUSH_ANGLE);
        delay(PUSH_DURATION_MS);
        ejectorServo.write(REST_ANGLE);
        digitalWrite(LED_NOK_PIN, LOW);
        Serial.print("ACK:");
        Serial.println(partId);
    }
}
