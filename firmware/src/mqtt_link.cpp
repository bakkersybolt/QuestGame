#include "mqtt_link.h"

#include <Arduino.h>
#include <WiFi.h>
#include <esp_idf_version.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <mqtt_client.h>
#include <string.h>

#include "boot_guard.h"
#include "certs.h"
#include "messages.h"
#include "remote_log.h"

namespace mqtt_link {

namespace {

constexpr size_t MAX_COMMAND_LEN = 512;

struct IncomingCommand {
    size_t len;
    char json[MAX_COMMAND_LEN];
};

esp_mqtt_client_handle_t client = nullptr;
QueueHandle_t commandQueue = nullptr;
volatile bool isConnected = false;
volatile unsigned long disconnectedAt = 0;

// esp-mqtt keeps pointers to these strings: they must live as long as the client
char uri[128];
char clientId[48];
char username[40];
char password[80];
char deviceId[40];
char statusTopic[96];
char cmdTopic[96];
char modeTopic[96];
char compassTopic[96];
char logChunkAckTopic[96];

// Acknowledged log chunks (topic log_chunk_ack), parsed in the esp-mqtt task and taken off in the main loop.
// A window of LOG_CHUNK_WINDOW chunks plus a few duplicates; a full queue only means a resend after 30 s.
constexpr size_t ACK_QUEUE_LENGTH = 8;
QueueHandle_t ackQueue = nullptr;

// The last received mode, set in the esp-mqtt task and read in the main loop
portMUX_TYPE modeLock = portMUX_INITIALIZER_UNLOCKED;
char pendingMode[16];
volatile bool modePending = false;
ModeHandler modeHandler = nullptr;

// The last received compass message (retained topic `compass`), same pattern as the mode
portMUX_TYPE compassLock = portMUX_INITIALIZER_UNLOCKED;
contract::CompassMessage pendingCompass;
volatile bool compassPending = false;
CompassHandler compassHandler = nullptr;
char offlinePayload[48];

// Runs in the esp-mqtt task: only fixed buffers and values that are safe to read from another task
void onConnected() {
    isConnected = true;
    char payload[192];  // info with ip and reset_reason is ~130 bytes
    if (contract::buildStatus(payload, sizeof(payload), contract::STATE_ONLINE)) {
        publish(contract::KIND_STATUS, payload, 1, true);
    }
    IPAddress addr = WiFi.localIP();
    char ip[16];
    snprintf(ip, sizeof(ip), "%u.%u.%u.%u", addr[0], addr[1], addr[2], addr[3]);
    if (contract::buildInfo(payload, sizeof(payload), FIRMWARE_VERSION, BOARD_NAME, ip, boot_guard::resetReason())) {
        publish(contract::KIND_INFO, payload, 1, true);
    } else {
        Serial.println("[error] info-bericht past niet in de buffer, niet verstuurd");
    }
    esp_mqtt_client_subscribe(client, cmdTopic, 1);
    esp_mqtt_client_subscribe(client, modeTopic, 1);
    esp_mqtt_client_subscribe(client, compassTopic, 1);
    esp_mqtt_client_subscribe(client, logChunkAckTopic, 1);
    LOG_INFO("MQTT verbonden met %s", uri);
}

bool isTopic(esp_mqtt_event_handle_t event, const char* topic) {
    return event->topic_len == static_cast<int>(strlen(topic)) && strncmp(event->topic, topic, event->topic_len) == 0;
}

void handleMode(esp_mqtt_event_handle_t event) {
    char mode[sizeof(pendingMode)];
    contract::ParseResult result = contract::parseMode(event->data, event->data_len, mode, sizeof(mode));
    if (result != contract::ParseResult::Ok) {
        Serial.printf("[warn] Ongeldige mode genegeerd (%s)\n", contract::errorCode(result));
        return;
    }
    portENTER_CRITICAL(&modeLock);
    strncpy(pendingMode, mode, sizeof(pendingMode));
    modePending = true;
    portEXIT_CRITICAL(&modeLock);
}

void handleCompass(esp_mqtt_event_handle_t event) {
    contract::CompassMessage message;
    contract::ParseResult result = contract::parseCompass(event->data, event->data_len, message);
    if (result != contract::ParseResult::Ok) {
        Serial.printf("[warn] Ongeldig kompasbericht genegeerd (%s)\n", contract::errorCode(result));
        return;
    }
    portENTER_CRITICAL(&compassLock);
    pendingCompass = message;
    compassPending = true;
    portEXIT_CRITICAL(&compassLock);
}

void handleLogChunkAck(esp_mqtt_event_handle_t event) {
    contract::LogChunkAck ack;
    contract::ParseResult result = contract::parseLogChunkAck(event->data, event->data_len, ack);
    if (result != contract::ParseResult::Ok) {
        Serial.printf("[warn] Ongeldige log_chunk_ack genegeerd (%s)\n", contract::errorCode(result));
        return;
    }
    if (xQueueSend(ackQueue, &ack, 0) != pdTRUE) {
        Serial.println("[warn] Wachtrij voor log_chunk_ack vol, bevestiging genegeerd");
    }
}

void onData(esp_mqtt_event_handle_t event) {
    // Only complete, small messages on our own cmd, mode, compass and log_chunk_ack topics; esp-mqtt splits
    // larger ones
    bool isMode = isTopic(event, modeTopic);
    bool isCompass = !isMode && isTopic(event, compassTopic);
    bool isLogChunkAck = !isMode && !isCompass && isTopic(event, logChunkAckTopic);
    if (!isMode && !isCompass && !isLogChunkAck && !isTopic(event, cmdTopic)) {
        return;
    }
    if (event->current_data_offset != 0 || event->data_len != event->total_data_len ||
        event->data_len >= static_cast<int>(MAX_COMMAND_LEN)) {
        Serial.println("[warn] Commando te groot, genegeerd");
        return;
    }
    if (isMode) {
        handleMode(event);
        return;
    }
    if (isCompass) {
        handleCompass(event);
        return;
    }
    if (isLogChunkAck) {
        handleLogChunkAck(event);
        return;
    }
    IncomingCommand cmd;
    cmd.len = event->data_len;
    memcpy(cmd.json, event->data, cmd.len);
    cmd.json[cmd.len] = '\0';
    if (xQueueSend(commandQueue, &cmd, 0) != pdTRUE) {
        Serial.println("[warn] Commandowachtrij vol, commando genegeerd");
    }
}

void onEvent(void* /*args*/, esp_event_base_t /*base*/, int32_t eventId, void* eventData) {
    auto event = static_cast<esp_mqtt_event_handle_t>(eventData);
    switch (static_cast<esp_mqtt_event_id_t>(eventId)) {
        case MQTT_EVENT_CONNECTED:
            onConnected();
            break;
        case MQTT_EVENT_DISCONNECTED:
            if (isConnected) {
                disconnectedAt = millis();
                Serial.println("[warn] MQTT verbinding verbroken, esp-mqtt probeert opnieuw");
            }
            isConnected = false;
            break;
        case MQTT_EVENT_DATA:
            onData(event);
            break;
        case MQTT_EVENT_ERROR:
            // Serial only: publishing a log is impossible without a connection
            Serial.printf("[warn] MQTT fout (type %d)\n", event->error_handle ? event->error_handle->error_type : -1);
            break;
        default:
            break;
    }
}

// esp-mqtt refuses a client with a CA certificate on a plain mqtt:// or ws:// URI (config conflict)
bool isSecureUri(const char* value) {
    return strncmp(value, "mqtts://", 8) == 0 || strncmp(value, "wss://", 6) == 0;
}

void copy(char* dst, size_t size, const char* src) {
    strncpy(dst, src, size - 1);
    dst[size - 1] = '\0';
}

}  // namespace

void begin(const DeviceConfig& cfg) {
    if (client) {
        return;
    }
    copy(uri, sizeof(uri), cfg.mqttUri);
    copy(username, sizeof(username), cfg.mqttUsername);
    copy(password, sizeof(password), cfg.mqttPassword);
    copy(deviceId, sizeof(deviceId), cfg.deviceId);
    // The broker only lets the device in with its own client id (dynamic security binds it to the account)
    copy(clientId, sizeof(clientId), cfg.deviceId);
    contract::buildTopic(statusTopic, sizeof(statusTopic), deviceId, contract::KIND_STATUS);
    contract::buildTopic(cmdTopic, sizeof(cmdTopic), deviceId, contract::KIND_CMD);
    contract::buildTopic(modeTopic, sizeof(modeTopic), deviceId, contract::KIND_MODE);
    contract::buildTopic(compassTopic, sizeof(compassTopic), deviceId, contract::KIND_COMPASS);
    contract::buildTopic(logChunkAckTopic, sizeof(logChunkAckTopic), deviceId, contract::KIND_LOG_CHUNK_ACK);
    contract::buildStatus(offlinePayload, sizeof(offlinePayload), contract::STATE_OFFLINE);

    commandQueue = xQueueCreate(4, sizeof(IncomingCommand));
    ackQueue = xQueueCreate(ACK_QUEUE_LENGTH, sizeof(contract::LogChunkAck));
    disconnectedAt = millis();

    // The components message can grow to ~1.3 KB with long explanations; the default buffer is 1 KB
    constexpr int OUT_BUFFER_SIZE = 2048;
    esp_mqtt_client_config_t config = {};
#if ESP_IDF_VERSION_MAJOR >= 5
    config.broker.address.uri = uri;
    if (isSecureUri(uri)) {
        config.broker.verification.certificate = ISRG_ROOT_CERTS;
    }
    config.credentials.client_id = clientId;
    config.credentials.username = username;
    config.credentials.authentication.password = password;
    config.session.last_will.topic = statusTopic;
    config.session.last_will.msg = offlinePayload;
    config.session.last_will.qos = 1;
    config.session.last_will.retain = 1;
    config.session.keepalive = 30;
    config.network.reconnect_timeout_ms = 5000;
    config.buffer.out_size = OUT_BUFFER_SIZE;
#else
    config.uri = uri;
    if (isSecureUri(uri)) {
        config.cert_pem = ISRG_ROOT_CERTS;
    }
    config.client_id = clientId;
    config.username = username;
    config.password = password;
    config.lwt_topic = statusTopic;
    config.lwt_msg = offlinePayload;
    config.lwt_qos = 1;
    config.lwt_retain = 1;
    config.keepalive = 30;
    config.reconnect_timeout_ms = 5000;
    config.out_buffer_size = OUT_BUFFER_SIZE;
#endif

    client = esp_mqtt_client_init(&config);
    if (!client) {
        LOG_ERROR("MQTT-client niet aangemaakt: controleer het broker-adres %s", uri);
        return;
    }
    esp_mqtt_client_register_event(client, static_cast<esp_mqtt_event_id_t>(ESP_EVENT_ANY_ID), onEvent, nullptr);
    esp_mqtt_client_start(client);
    LOG_INFO("MQTT verbinden met %s als %s...", uri, username);
}

bool connected() {
    return isConnected;
}

unsigned long disconnectedForMs() {
    return isConnected ? 0 : millis() - disconnectedAt;
}

bool publish(const char* kind, const char* payload, int qos, bool retain) {
    if (!client || !isConnected) {
        return false;
    }
    char topic[96];
    if (!contract::buildTopic(topic, sizeof(topic), deviceId, kind)) {
        return false;
    }
    return esp_mqtt_client_publish(client, topic, payload, 0, qos, retain ? 1 : 0) >= 0;
}

void onMode(ModeHandler handler) {
    modeHandler = handler;
}

void onCompass(CompassHandler handler) {
    compassHandler = handler;
}

void maintain() {
    if (modePending) {
        char mode[sizeof(pendingMode)];
        portENTER_CRITICAL(&modeLock);
        memcpy(mode, pendingMode, sizeof(mode));
        modePending = false;
        portEXIT_CRITICAL(&modeLock);
        if (modeHandler) {
            modeHandler(mode);
        }
    }
    if (compassPending) {
        contract::CompassMessage message;
        portENTER_CRITICAL(&compassLock);
        message = pendingCompass;
        compassPending = false;
        portEXIT_CRITICAL(&compassLock);
        if (compassHandler) {
            compassHandler(message);
        }
    }
}

bool popCommand(char* buf, size_t size, size_t& len) {
    IncomingCommand cmd;
    if (!commandQueue || xQueueReceive(commandQueue, &cmd, 0) != pdTRUE || cmd.len >= size) {
        return false;
    }
    memcpy(buf, cmd.json, cmd.len + 1);
    len = cmd.len;
    return true;
}

bool popLogChunkAck(contract::LogChunkAck& out) {
    return ackQueue && xQueueReceive(ackQueue, &out, 0) == pdTRUE;
}

void useBroker(const char* newUri) {
    if (!client || strcmp(newUri, uri) == 0) {
        return;
    }
    copy(uri, sizeof(uri), newUri);
    LOG_INFO("Andere broker gebruiken: %s", uri);
    esp_mqtt_client_stop(client);
    esp_mqtt_client_set_uri(client, uri);
    disconnectedAt = millis();
    esp_mqtt_client_start(client);
}

const char* brokerUri() {
    return uri;
}

}  // namespace mqtt_link
