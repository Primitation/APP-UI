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
		return I < 0 ? INDEX_NONE : int32(I);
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
