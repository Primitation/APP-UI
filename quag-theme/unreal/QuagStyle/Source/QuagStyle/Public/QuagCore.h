// The shared C core (libquag) for Unreal code: the same texts and rules as the Rust, Python and Solid apps.
// FString in, FString out; the C API (quag.h) stays available for anything not wrapped here.

#pragma once

#include "CoreMinimal.h"
#include "quag.h"

enum class EQuagStatus : uint8;

/** How much of a range of lines is picked (a hunk's or a file's checkbox). */
enum class EQuagPick : uint8 { None, Some, All };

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
	/** The label with this name (any case), -1 when there is none. */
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

	// Selection, as every Quag stack: one byte per item (0 = not selected), and an anchor (-1 = none).
	/** A click on item I: plain = only it; bToggle (Ctrl) = it in or out; bRange (Shift) = from the anchor. Returns
	 *  the new anchor. */
	QUAGSTYLE_API int32 SelectClick(TArray<uint8>& Sel, int32 Anchor, int32 I, bool bToggle, bool bRange);
	/** ↑ ↓ by Delta from Cursor; bExtend (Shift) runs from Anchor. Returns the new cursor (without bExtend, also
	 *  the new anchor). */
	QUAGSTYLE_API int32 SelectMove(TArray<uint8>& Sel, int32 Anchor, int32 Cursor, int32 Delta, bool bExtend);
	/** Ctrl A. */
	QUAGSTYLE_API void SelectAll(TArray<uint8>& Sel);
	/** A click or a drag over diff lines From..To: the pickable ones take the opposite of From's state. */
	QUAGSTYLE_API void PickRange(TArray<uint8>& Picked, const TArray<uint8>& Pickable, int32 From, int32 To);
	/** A hunk's handle: all picked → none, else all. */
	QUAGSTYLE_API void PickBlock(TArray<uint8>& Picked, const TArray<uint8>& Pickable, int32 From, int32 To);
	QUAGSTYLE_API EQuagPick PickState(const TArray<uint8>& Picked, const TArray<uint8>& Pickable, int32 From, int32 To);
	/** Where a menu of Size opened at At goes inside Screen (right / below, flipped when it doesn't fit). */
	QUAGSTYLE_API FVector2D MenuPlace(FVector2D At, FVector2D Size, FVector2D Screen);
}
