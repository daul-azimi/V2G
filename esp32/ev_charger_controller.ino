/*
 * EV Charger Controller for ESP32
 * Controls 3 LEDs representing 3 EV chargers
 * LED States: 0=off, 1=charging(green), 2=v2g(blue), 3=error(red)
 */

#include <ArduinoJson.h>

#define LED_1_RED    25
#define LED_1_GREEN  26
#define LED_1_BLUE   27

#define LED_2_RED    32
#define LED_2_GREEN  33
#define LED_2_BLUE   14

#define LED_3_RED    12
#define LED_3_GREEN  13
#define LED_3_BLUE   15
// Fade configuration (optional - untuk smooth transition)
#define FADE_STEPS 20
#define FADE_DELAY 10

int ledStates[3] = {0, 0, 0};
StaticJsonDocument<512> doc;

void setup() {
  Serial.begin(115200);
  
  pinMode(LED_1_RED, OUTPUT);
  pinMode(LED_1_GREEN, OUTPUT);
  pinMode(LED_1_BLUE, OUTPUT);
  pinMode(LED_2_RED, OUTPUT);
  pinMode(LED_2_GREEN, OUTPUT);
  pinMode(LED_2_BLUE, OUTPUT);
  pinMode(LED_3_RED, OUTPUT);
  pinMode(LED_3_GREEN, OUTPUT);
  pinMode(LED_3_BLUE, OUTPUT);
  
  setAllLEDsOff();
  Serial.println("{\"status\":\"ready\",\"device\":\"ESP32_EV_Charger\"}");
}

void loop() {
  if (Serial.available() > 0) {
    String jsonStr = Serial.readStringUntil('\n');
    processCommand(jsonStr);
  }
  delay(100);
}

void processCommand(String jsonStr) {
  DeserializationError error = deserializeJson(doc, jsonStr);
  if (error) {
    sendError("Invalid JSON");
    return;
  }
  
  String type = doc["type"];
  
  if (type == "set_led") {
    int ledId = doc["led_id"];
    int state = doc["state"];
    if (ledId >= 0 && ledId <= 2 && state >= 0 && state <= 3) {
      setLEDState(ledId, state);
      sendResponse("led_set", ledId, state);
    } else {
      sendError("Invalid LED ID or state");
    }
  }
  else if (type == "set_all_leds") {
    JsonArray states = doc["states"];
    if (states.size() == 3) {
      for (int i = 0; i < 3; i++) {
        setLEDState(i, states[i]);
      }
      sendResponse("all_leds_set", -1, -1);
    }
  }
  else if (type == "charger_status") {
    int chargerId = doc["charger_id"];
    String mode = doc["mode"];
    int state = 0;
    if (mode == "charging") state = 1;
    else if (mode == "v2g") state = 2;
    else if (mode == "error") state = 3;
    if (chargerId >= 0 && chargerId <= 2) {
      setLEDState(chargerId, state);
    }
  }
  else if (type == "get_status") {
    sendStatus();
  }
}

void setLEDState(int ledId, int state) {
  if (ledId < 0 || ledId > 2) return;
  ledStates[ledId] = state;
  
  int redPin, greenPin, bluePin;
  switch(ledId) {
    case 0: redPin = LED_1_RED; greenPin = LED_1_GREEN; bluePin = LED_1_BLUE; break;
    case 1: redPin = LED_2_RED; greenPin = LED_2_GREEN; bluePin = LED_2_BLUE; break;
    case 2: redPin = LED_3_RED; greenPin = LED_3_GREEN; bluePin = LED_3_BLUE; break;
  }
  
  digitalWrite(redPin, LOW);
  digitalWrite(greenPin, LOW);
  digitalWrite(bluePin, LOW);
  
  switch(state) {
    case 1: digitalWrite(greenPin, HIGH); break;  // Charging
    case 2: digitalWrite(bluePin, HIGH); break;   // V2G
    case 3: digitalWrite(redPin, HIGH); break;    // Error
  }
}

void setAllLEDsOff() {
  for (int i = 0; i < 3; i++) setLEDState(i, 0);
}

void sendResponse(String action, int ledId, int state) {
  StaticJsonDocument<256> response;
  response["type"] = "response";
  response["action"] = action;
  response["led_id"] = ledId;
  response["state"] = state;
  response["timestamp"] = millis();
  serializeJson(response, Serial);
  Serial.println();
}

void sendStatus() {
  StaticJsonDocument<256> status;
  status["type"] = "status";
  status["device"] = "ESP32_EV_Charger";
  JsonArray states = status.createNestedArray("led_states");
  for (int i = 0; i < 3; i++) states.add(ledStates[i]);
  status["timestamp"] = millis();
  serializeJson(status, Serial);
  Serial.println();
}

void sendError(String message) {
  StaticJsonDocument<256> error;
  error["type"] = "error";
  error["message"] = message;
  error["timestamp"] = millis();
  serializeJson(error, Serial);
  Serial.println();
}