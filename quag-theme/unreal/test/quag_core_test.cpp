#include "QuagCore.h"
#include "QuagStyle.h"
#include <cstdio>
static int fails = 0;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); ++fails; } } while (0)
int main() {
  CHECK(QuagCore::Bytes(1280) == FString(u"1.3 KiB"));
  CHECK(QuagCore::BytesOf(412ull << 20, 512ull << 20) == FString(u"412 / 512 MiB"));
  CHECK(QuagCore::Age(12) == FString(u"12s ago"));
  CHECK(QuagCore::Uptime(12000) == FString(u"3h 20m"));
  CHECK(QuagCore::Delta(0.12) == FString(u"▲ +12.0%"));
  CHECK(QuagCore::Delta(0.0001) == FString(u"= 0%"));
  CHECK(QuagCore::Truncate(u"日本語", 4) == FString(u"日…"));
  CHECK(QuagCore::Truncate(u"short", 10) == FString(u"short"));
  CHECK(QuagCore::ShortId(u"sha256:0123456789abcdef") == FString(u"0123456789ab"));
  CHECK(QuagCore::Secret(u"abcdefgh3f9a").S.size() > 4 && QuagCore::Secret(u"abcdefgh3f9a").S.substr(QuagCore::Secret(u"abcdefgh3f9a").S.size() - 4) == u"3f9a");
  CHECK(QuagCore::Icon(EQuagStatus::Ok) == FString(u"✓") && QuagCore::Icon(EQuagStatus::Err) == FString(u"✗"));
  std::u16string unit(100, u'x');
  CHECK(QuagCore::Num(3.5, FString(unit.c_str())).S.size() > 100);  // longer than the first buffer
  const TArray<float> Sh = QuagCore::Shares({1.f, 3.f});
  CHECK(Sh.Num() == 2 && Sh[0] == 0.25f && Sh[1] == 0.75f);
  CHECK(QuagCore::Shares({0.f, 0.f})[1] == 0.f);
  CHECK(!QuagCore::UsageStatus(0.5).IsSet() && QuagCore::UsageStatus(0.9).GetValue() == EQuagStatus::Warn);
  CHECK(QuagCore::DeltaStatus(0.12, false).GetValue() == EQuagStatus::Err && !QuagCore::DeltaStatus(0.0, true).IsSet());
  CHECK(QuagCore::FreshnessStatus(45).GetValue() == EQuagStatus::Warn);
  const FLinearColor Bg = QuagColors::Bg(), Soft = QuagColors::QuagSoft();
  CHECK(Bg.C.R == 0x0E && Bg.C.G == 0x16 && Bg.C.B == 0x20 && Bg.C.A == 255);
  CHECK(Soft.C.R == 0x84 && Soft.C.G == 0xD6 && Soft.C.B == 0xF7 && Soft.C.A == 0x2E);
  CHECK(QuagColors::Err().C.R == 0xF2 && QuagColors::Gill().C.B == 0xD6);
  std::printf("%s (%d failed)\n", fails ? "FAILED" : "ok", fails);
  return fails != 0;
}
