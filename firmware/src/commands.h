#pragma once

#include <stddef.h>

// Executes commands from the backend and answers each with an ack (devices/<id>/ack).
// A new command: contract/messages.json first, then here (skill device-koppeling).
namespace commands {

void handle(const char* json, size_t len);

}  // namespace commands
