cmake_minimum_required(VERSION 3.16)
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/include/quag.h" QUAG_H)
string(REGEX MATCH "#define QUAG_VERSION \"([0-9.]+)\"" _ "${QUAG_H}")
project(libquag VERSION ${CMAKE_MATCH_1} LANGUAGES C)

# libquag: the shared core of Quag. Static by default; -DBUILD_SHARED_LIBS=ON for a shared library.
# -DQUAG_SANITIZE=ON builds the tests with AddressSanitizer + UBSan (gcc / clang).
option(QUAG_SANITIZE "Build with AddressSanitizer and UBSan" OFF)
option(QUAG_TESTS "Build the tests" ON)
# The core is C99 and C11 clean. "none" = the compiler's default (MSVC: its older C mode), which is how older
# Unreal versions build the plugin's .c files; CI builds it that way too.
set(QUAG_C_STANDARD "11" CACHE STRING "C standard: 99, 11, 17, or none for the compiler's default")

if(NOT QUAG_C_STANDARD STREQUAL "none")
  set(CMAKE_C_STANDARD ${QUAG_C_STANDARD})
  set(CMAKE_C_STANDARD_REQUIRED ON)
  set(CMAKE_C_EXTENSIONS OFF)
endif()

file(GLOB QUAG_SOURCES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/src/*.c")
add_library(quag ${QUAG_SOURCES})
target_include_directories(quag PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)
if(BUILD_SHARED_LIBS)
  target_compile_definitions(quag PUBLIC QUAG_SHARED PRIVATE QUAG_BUILDING)
  set_target_properties(quag PROPERTIES C_VISIBILITY_PRESET hidden)
elseif(MSVC)
  # quag.lib is the DLL's import library; the static library gets its own name so both can ship together.
  set_target_properties(quag PROPERTIES OUTPUT_NAME quag_static)
endif()
if(MSVC)
  target_compile_options(quag PRIVATE /W4 /WX /utf-8)
else()
  target_compile_options(quag PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Wundef -Wimplicit-fallthrough
    -Wmissing-prototypes -Wstrict-prototypes -Wcast-qual -Wdouble-promotion -Werror)
  find_library(MATH_LIB m)
  if(MATH_LIB)
    target_link_libraries(quag PUBLIC ${MATH_LIB})
  endif()
endif()
if(QUAG_SANITIZE AND NOT MSVC)
  target_compile_options(quag PUBLIC -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  target_link_options(quag PUBLIC -fsanitize=address,undefined)
endif()

install(TARGETS quag)
install(FILES include/quag.h DESTINATION include)

if(QUAG_TESTS)
  enable_testing()
  add_executable(test_cases tests/test_cases.c)
  target_link_libraries(test_cases PRIVATE quag)
  if(MSVC)
    target_compile_options(test_cases PRIVATE /utf-8)
  endif()
  add_test(NAME cases COMMAND test_cases "${CMAKE_CURRENT_SOURCE_DIR}/cases.tsv")
endif()
