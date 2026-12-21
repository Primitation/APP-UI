// Minimal stand-ins for the Unreal types QuagCore uses (a smoke test, not Unreal).
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <string>
#include <vector>
#include <optional>
#include <initializer_list>
typedef uint8_t uint8; typedef uint32_t uint32; typedef unsigned long long uint64; typedef int32_t int32;
typedef char ANSICHAR; typedef char16_t TCHAR;
enum UTF8CHAR : unsigned char {};  // Unreal 5: a distinct type, not char
#define TEXT(x) u##x
#define QUAGSTYLE_API
struct FString {
  std::u16string S;
  FString() {}
  FString(const TCHAR* p) : S(p) {}
  FString(int32 n, const TCHAR* p) : S(p, size_t(n)) {}
  const TCHAR* operator*() const { return S.c_str(); }
  FString operator+(const TCHAR* o) const { FString r = *this; r.S += o; return r; }
  bool operator==(const FString& o) const { return S == o.S; }
};
template <class T> struct TArray {
  std::vector<T> V;
  TArray() {}
  TArray(std::initializer_list<T> l) : V(l) {}
  void Reserve(int32 n) { V.reserve(size_t(n)); }
  void Add(const T& x) { V.push_back(x); }
  void SetNumZeroed(int32 n) { V.assign(size_t(n), T{}); }
  void SetNumUninitialized(int32 n) { V.resize(size_t(n)); }
  T* GetData() { return V.data(); }
  const T* GetData() const { return V.data(); }
  int32 Num() const { return int32(V.size()); }
  bool IsValidIndex(int32 i) const { return i >= 0 && i < Num(); }
  const T& operator[](int32 i) const { return V[size_t(i)]; }
  typename std::vector<T>::const_iterator begin() const { return V.begin(); }
  typename std::vector<T>::const_iterator end() const { return V.end(); }
};
struct FVector2D {
  double X = 0, Y = 0;
  FVector2D() {}
  FVector2D(double x, double y) : X(x), Y(y) {}
};
template <class T> struct TOptional {
  std::optional<T> O;
  TOptional() {}
  TOptional(const T& v) : O(v) {}
  bool IsSet() const { return O.has_value(); }
  const T& GetValue() const { return *O; }
};
namespace FMath { template <class T> T Max(T a, T b) { return a < b ? b : a; } template <class T> T Min(T a, T b) { return b < a ? b : a; } }
struct FCStringAnsi { static int32 Strlen(const ANSICHAR* s) { return int32(strlen(s)); } };
struct FTCHARToUTF8 {
  std::string B;
  explicit FTCHARToUTF8(const TCHAR* s) {
    for (size_t i = 0; s[i]; ++i) {
      uint32 c = s[i];
      if (c >= 0xD800 && c < 0xDC00 && s[i + 1]) { c = 0x10000 + ((c - 0xD800) << 10) + (uint32(s[i + 1]) - 0xDC00); ++i; }
      if (c < 0x80) B += char(c);
      else if (c < 0x800) { B += char(0xC0 | (c >> 6)); B += char(0x80 | (c & 63)); }
      else if (c < 0x10000) { B += char(0xE0 | (c >> 12)); B += char(0x80 | ((c >> 6) & 63)); B += char(0x80 | (c & 63)); }
      else { B += char(0xF0 | (c >> 18)); B += char(0x80 | ((c >> 12) & 63)); B += char(0x80 | ((c >> 6) & 63)); B += char(0x80 | (c & 63)); }
    }
  }
  const UTF8CHAR* Get() const { return reinterpret_cast<const UTF8CHAR*>(B.data()); }
  int32 Length() const { return int32(B.size()); }
};
struct FUTF8ToTCHAR {
  std::u16string W;
  FUTF8ToTCHAR(const ANSICHAR* s, int32 n) {
    const unsigned char* p = reinterpret_cast<const unsigned char*>(s);
    for (int32 i = 0; i < n;) {
      uint32 c = p[i]; int k = c < 0x80 ? 0 : c < 0xE0 ? 1 : c < 0xF0 ? 2 : 3;
      c = k == 0 ? c : k == 1 ? c & 31 : k == 2 ? c & 15 : c & 7;
      for (int j = 1; j <= k; ++j) c = (c << 6) | (p[i + j] & 63);
      i += k + 1;
      if (c >= 0x10000) { c -= 0x10000; W += char16_t(0xD800 + (c >> 10)); W += char16_t(0xDC00 + (c & 1023)); }
      else W += char16_t(c);
    }
  }
  const TCHAR* Get() const { return W.c_str(); }
  int32 Length() const { return int32(W.size()); }
};
struct FColor { uint8 R, G, B, A; FColor(uint8 r, uint8 g, uint8 b, uint8 a) : R(r), G(g), B(b), A(a) {} };
struct FLinearColor { FColor C; explicit FLinearColor(FColor c) : C(c) {} };
