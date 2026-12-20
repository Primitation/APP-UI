// The shared C core (libquag) for Unreal code: the same texts and rules as the Rust, Python and Solid apps.
// FString in, FString out; the C API (quag.h) stays available for anything not wrapped here.

#pragma once

#include "CoreMinimal.h"
#include "quag.h"

enum class EQuagStatus : uint8;

namespace QuagCore
{
	/** "512 B", "8.5 KiB", "412 MiB", "1.4 GiB" */
	QUAGSTYLE_API FString Bytes(uint64 N);
	/** "412 / 512 MiB" (the limit's unit) */
	QUAGSTYLE_API FString BytesOf(uint64 Used, uint64 Limit);
	/** "now", "12s ago", "3m ago", "2h ago", "4d ago" */
	QUAGSTYLE_API FString Age(uint64 Secs);
	/** "45s", "12m", "3h 20m", "2d 4h" */
	QUAGSTYLE_API FString Uptime(uint64 Secs);
	/** "0.25 s", "12.5 ms", "144 fps" */
	QUAGSTYLE_API FString Num(double V, const FString& Unit = FString());
	/** "▲ +12.0%" / "▼ -3.0%" / "= 0%" */
	QUAGSTYLE_API FString Delta(double Change);
	/** "updated 3s ago" or "stale 45s" */
	QUAGSTYLE_API FString Freshness(uint64 AgeSecs, uint64 StaleAfter = QUAG_STALE_AFTER_SECS);
	/** An id or digest shortened to 12 characters, "sha256:" dropped. */
	QUAGSTYLE_API FString ShortId(const FString& Id);
	/** "pink" for label 5 ("" out of range): what a plugin saves for a label. */
	QUAGSTYLE_API FString LabelName(int32 I);
	/** The label with this name (any case), INDEX_NONE when there is none. */
	QUAGSTYLE_API int32 LabelOf(const FString& Name);
	/** "••••••••3f9a" */
	QUAGSTYLE_API FString Secret(const FString& Value);
	/** Cut to `Cells` terminal cells (wide CJK / emoji = 2), ending with "…". */
	QUAGSTYLE_API FString Truncate(const FString& S, int32 Cells);
	/** Each weight's share of the total (0–1); all 0 when the total is 0. */
	QUAGSTYLE_API TArray<float> Shares(const TArray<float>& Weights);
	/** A "nice" step (1, 2, 5 × 10^n) for `Span` shown with about `Ticks` labels. */
	QUAGSTYLE_API double RulerStep(double Span, double Ticks);

	/** The status a value has (None = neutral, as TOptional). */
	QUAGSTYLE_API TOptional<EQuagStatus> StatusOf(quag_status S);
	QUAGSTYLE_API TOptional<EQuagStatus> DeltaStatus(double Change, bool bHigherIsBetter);
	QUAGSTYLE_API TOptional<EQuagStatus> UsageStatus(double Ratio);
	QUAGSTYLE_API TOptional<EQuagStatus> FreshnessStatus(uint64 AgeSecs, uint64 StaleAfter = QUAG_STALE_AFTER_SECS);
	/** "✓" "!" "✗" "i": status never relies on color alone. */
	QUAGSTYLE_API FString Icon(EQuagStatus S);
}
