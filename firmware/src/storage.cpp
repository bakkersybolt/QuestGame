#include "storage.h"

#include <Arduino.h>
#include <SD.h>
#include <SPI.h>

#include "components.h"
#include "pins.h"

namespace storage {

namespace {

constexpr unsigned long RETRY_MS = 30000;
constexpr uint32_t SPI_HZ = 4000000;

SPIClass spi(FSPI);
bool mounted = false;
unsigned long lastTry = 0;

void tryMount() {
    lastTry = millis();
    SD.end();
    if (!SD.begin(pins::SD_CS, spi, SPI_HZ) || SD.cardType() == CARD_NONE) {
        SD.end();
        components::set(components::Id::Storage, components::State::Missing, "geen kaart (of breakout niet gevonden)");
        return;
    }
    mounted = true;
    char detail[64];
    snprintf(detail, sizeof(detail), "kaart van %.1f GB", SD.cardSize() / 1e9);
    components::set(components::Id::Storage, components::State::Ok, detail);
}

}  // namespace

void begin() {
    spi.begin(pins::SD_SCK, pins::SD_MISO, pins::SD_MOSI, pins::SD_CS);
    tryMount();
}

void maintain() {
    // Pulling a card out is not noticed yet (the SD library keeps the card type); that comes with writing to it
    if (!mounted && millis() - lastTry >= RETRY_MS) {
        tryMount();
    }
}

}  // namespace storage
