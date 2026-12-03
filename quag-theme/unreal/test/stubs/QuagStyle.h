// Stand-in for the plugin's QuagStyle.h (which needs Slate): EQuagStatus, plus the real QuagColors block that
// run.sh cuts out of the plugin's header.
#pragma once
#include "CoreMinimal.h"
#include "quag.h"
enum class EQuagStatus : uint8 { Ok, Warn, Err, Info };
#include "colors_block.h"
