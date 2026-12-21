#include "QuagCore.h"
#include "QuagStyle.h"

namespace
{
	/** UTF-8 bytes from the core → FString. */
	FString QuagFromUtf8(const char* Bytes, size_t Len)
	{
		const FUTF8ToTCHAR Conv(reinterpret_cast<const ANSICHAR*>(Bytes), int32(Len));
		return FString(Conv.Length(), Conv.Get());
	}

	/** A core function that writes UTF-8 into a buffer and returns the length it needs. */
	template <typename F>
	FString QuagText(F&& Write)
	{
		char Small[64];
		const size_t N = Write(Small, sizeof(Small));
		if (N < sizeof(Small))
		{
			return QuagFromUtf8(Small, N);
		}
		TArray<char> Big;
		Big.SetNumUninitialized(int32(N + 1));
		return QuagFromUtf8(Big.GetData(), Write(Big.GetData(), size_t(Big.Num())));
	}

	/** An FString as the core's (pointer, length) view; keeps the UTF-8 alive while it lives. */
	struct FQuagView
	{
		explicit FQuagView(const FString& S) : Utf8(*S) {}
		const char* Bytes() const { return reinterpret_cast<const char*>(Utf8.Get()); }
		quag_str Get() const { return quag_str{ Bytes(), size_t(Utf8.Length()) }; }
		FTCHARToUTF8 Utf8;
	};

	FString QuagPart(const FQuagView& V, quag_span Sp) { return QuagFromUtf8(V.Bytes() + Sp.start, Sp.len); }

	quag_status ToCoreStatus(EQuagStatus S)
	{
		switch (S)
		{
			case EQuagStatus::Ok:   return QUAG_STATUS_OK;
			case EQuagStatus::Warn: return QUAG_STATUS_WARN;
			case EQuagStatus::Err:  return QUAG_STATUS_ERR;
			default:                return QUAG_STATUS_INFO;
		}
	}
}

namespace QuagCore
{
	FString Bytes(uint64 N) { return QuagText([N](char* O, size_t C) { return quag_fmt_bytes(O, C, N); }); }
	FString BytesOf(uint64 Used, uint64 Limit) { return QuagText([=](char* O, size_t C) { return quag_fmt_bytes_of(O, C, Used, Limit); }); }
	FString Age(uint64 Secs) { return QuagText([Secs](char* O, size_t C) { return quag_fmt_age(O, C, Secs); }); }
	FString Uptime(uint64 Secs) { return QuagText([Secs](char* O, size_t C) { return quag_fmt_uptime(O, C, Secs); }); }

	FString Num(double V, const FString& Unit)
	{
		const FQuagView U(Unit);
		return QuagText([&](char* O, size_t C) { return quag_fmt_num(O, C, V, U.Get()); });
	}

	FString Delta(double Change) { return QuagText([Change](char* O, size_t C) { return quag_fmt_delta(O, C, Change); }); }

	FString Freshness(uint64 AgeSecs, uint64 StaleAfter)
	{
		return QuagText([=](char* O, size_t C) { return quag_fmt_freshness(O, C, AgeSecs, StaleAfter); });
	}

	FString ShortId(const FString& Id)
	{
		const FQuagView V(Id);
		return QuagPart(V, quag_short_id(V.Get()));
	}

	FString LabelName(int32 I)
	{
		const char* N = quag_label_name(I);
		return QuagFromUtf8(N, size_t(FCStringAnsi::Strlen(N)));
	}

	int32 LabelOf(const FString& Name)
	{
		const FQuagView V(Name);
		const int I = quag_label_of(V.Get());
		return int32(I); // -1: none
	}

	FString Secret(const FString& Value)
	{
		const FQuagView V(Value);
		return QuagText([&](char* O, size_t C) { return quag_fmt_secret(O, C, V.Get()); });
	}

	FString Truncate(const FString& S, int32 Cells)
	{
		const FQuagView V(S);
		bool bEllipsis = false;
		const size_t Keep = quag_truncate(V.Get(), size_t(FMath::Max(Cells, 0)), &bEllipsis);
		return QuagPart(V, quag_span{ 0, Keep }) + (bEllipsis ? TEXT("…") : TEXT(""));
	}

	TArray<float> Shares(const TArray<float>& Weights)
	{
		TArray<double> In, Out;
		In.Reserve(Weights.Num());
		for (const float W : Weights) { In.Add(W); }
		Out.SetNumZeroed(Weights.Num());
		quag_shares(In.GetData(), Out.GetData(), size_t(In.Num()));
		TArray<float> Result;
		Result.Reserve(Out.Num());
		for (const double S : Out) { Result.Add(float(S)); }
		return Result;
	}

	double RulerStep(double Span, double Ticks) { return quag_ruler_step(Span, Ticks); }

	static size_t QuagIndex(int32 I) { return I < 0 ? SIZE_MAX : size_t(I); }
	static int32 QuagIndexOut(size_t I, int32 N) { return I >= size_t(FMath::Max(N, 0)) ? -1 : int32(I); }

	int32 SelectClick(TArray<uint8>& Sel, int32 Anchor, int32 I, bool bToggle, bool bRange)
	{
		const unsigned Mods = (bToggle ? unsigned(QUAG_SELECT_TOGGLE) : 0u) | (bRange ? unsigned(QUAG_SELECT_RANGE) : 0u);
		return QuagIndexOut(quag_select_click(Sel.GetData(), size_t(Sel.Num()), QuagIndex(Anchor), QuagIndex(I), Mods), Sel.Num());
	}

	int32 SelectMove(TArray<uint8>& Sel, int32 Anchor, int32 Cursor, int32 Delta, bool bExtend)
	{
		return int32(quag_select_move(Sel.GetData(), size_t(Sel.Num()), QuagIndex(Anchor), size_t(FMath::Max(Cursor, 0)), ptrdiff_t(Delta), bExtend));
	}

	void SelectAll(TArray<uint8>& Sel) { quag_select_all(Sel.GetData(), size_t(Sel.Num())); }

	void PickRange(TArray<uint8>& Picked, const TArray<uint8>& Pickable, int32 From, int32 To)
	{
		quag_pick_range(Picked.GetData(), Pickable.GetData(), size_t(FMath::Min(Picked.Num(), Pickable.Num())), size_t(FMath::Max(From, 0)), size_t(FMath::Max(To, 0)));
	}

	void PickBlock(TArray<uint8>& Picked, const TArray<uint8>& Pickable, int32 From, int32 To)
	{
		quag_pick_block(Picked.GetData(), Pickable.GetData(), size_t(FMath::Min(Picked.Num(), Pickable.Num())), size_t(FMath::Max(From, 0)), size_t(FMath::Max(To, 0)));
	}

	EQuagPick PickState(const TArray<uint8>& Picked, const TArray<uint8>& Pickable, int32 From, int32 To)
	{
		const int S = quag_pick_state(Picked.GetData(), Pickable.GetData(), size_t(FMath::Min(Picked.Num(), Pickable.Num())), size_t(FMath::Max(From, 0)), size_t(FMath::Max(To, 0)));
		return S == 2 ? EQuagPick::All : S == 1 ? EQuagPick::Some : EQuagPick::None;
	}

	FVector2D MenuPlace(FVector2D At, FVector2D Size, FVector2D Screen)
	{
		double X = 0, Y = 0;
		quag_menu_place(At.X, At.Y, Size.X, Size.Y, Screen.X, Screen.Y, &X, &Y);
		return FVector2D(X, Y);
	}

	TOptional<EQuagStatus> StatusOf(quag_status S)
	{
		switch (S)
		{
			case QUAG_STATUS_OK:   return EQuagStatus::Ok;
			case QUAG_STATUS_WARN: return EQuagStatus::Warn;
			case QUAG_STATUS_ERR:  return EQuagStatus::Err;
			case QUAG_STATUS_INFO: return EQuagStatus::Info;
			default:               return {};
		}
	}

	TOptional<EQuagStatus> DeltaStatus(double Change, bool bHigherIsBetter) { return StatusOf(quag_delta_status(Change, bHigherIsBetter)); }
	TOptional<EQuagStatus> UsageStatus(double Ratio) { return StatusOf(quag_usage_status(Ratio)); }
	TOptional<EQuagStatus> FreshnessStatus(uint64 AgeSecs, uint64 StaleAfter) { return StatusOf(quag_freshness_status(AgeSecs, StaleAfter)); }

	FString Icon(EQuagStatus S)
	{
		const char* I = quag_status_icon(ToCoreStatus(S));
		return QuagFromUtf8(I, size_t(FCStringAnsi::Strlen(I)));
	}
}
