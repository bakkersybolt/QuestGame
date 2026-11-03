#pragma once

// The microSD breakout (ADA-254) on SPI2: CLK 17, MOSI 15, MISO 16, CS 9. Only checks whether a card is there
// (and how big it is); writing photos and audio comes later. Without a card it looks again every 30 s.
namespace storage {

void begin();
void maintain();

}  // namespace storage
