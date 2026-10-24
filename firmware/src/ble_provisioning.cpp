#include "ble_provisioning.h"

#ifndef BLE_PROVISIONING
#define BLE_PROVISIONING 0
#endif

#if BLE_PROVISIONING
#include <Arduino.h>
#include <NimBLEDevice.h>

#include "remote_log.h"
#include "serial_console.h"

namespace ble_provisioning {

namespace {
NimBLECharacteristic* statusChar = nullptr;
char pending[512];
volatile size_t pendingLen = 0;
volatile bool hasPending = false;
unsigned long restartAt = 0;

class ConfigCallbacks : public NimBLECharacteristicCallbacks {
    // Runs in the BLE task: copy only, handle in maintain()
    void onWrite(NimBLECharacteristic* characteristic) override {
        std::string value = characteristic->getValue();
        if (hasPending || value.size() >= sizeof(pending)) {
            return;
        }
        memcpy(pending, value.data(), value.size());
        pending[value.size()] = '\0';
        pendingLen = value.size();
        hasPending = true;
    }
};
}  // namespace

void begin() {
    char name[32];
    snprintf(name, sizeof(name), "%s-setup", APP_SLUG);
    NimBLEDevice::init(name);
    NimBLEServer* server = NimBLEDevice::createServer();
    NimBLEService* service = server->createService(SERVICE_UUID);
    NimBLECharacteristic* config = service->createCharacteristic(CONFIG_CHAR_UUID, NIMBLE_PROPERTY::WRITE);
    config->setCallbacks(new ConfigCallbacks());
    statusChar = service->createCharacteristic(STATUS_CHAR_UUID, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
    statusChar->setValue("{\"provisioned\":false}");
    service->start();
    NimBLEAdvertising* advertising = NimBLEDevice::getAdvertising();
    advertising->addServiceUUID(SERVICE_UUID);
    advertising->start();
    LOG_INFO("BLE-instellen actief als '%s'", name);
}

void maintain() {
    if (hasPending) {
        char reply[128];
        bool ok = serial_console::applyProvisioning(pending, pendingLen, reply, sizeof(reply));
        statusChar->setValue(reply);
        statusChar->notify();
        hasPending = false;
        if (ok) {
            restartAt = millis() + 1000;  // give the notification time to arrive
        }
    }
    if (restartAt && static_cast<long>(millis() - restartAt) >= 0) {
        ESP.restart();
    }
}

}  // namespace ble_provisioning
#else
namespace ble_provisioning {
void begin() {}
void maintain() {}
}  // namespace ble_provisioning
#endif
