#pragma once
#include <string>
#include <deque>
#include <vector>
#include <stdint.h>
#include <cstddef>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
struct SerialMock {
 std::deque<char> input; std::string output;
 void begin(int b){ if(b!=115200) std::abort(); }
 int available(){return input.size();}
 int read(){char c=input.front();input.pop_front();return c;}
 void inject(const std::string& s){for(char c:s)input.push_back(c);}
 template<typename T> void print(T t){output+=std::to_string(t);}
 void print(const char* t){output+=t;}
 template<typename T> void println(T t){print(t);output+="\n";}
 void printf(const char* fmt,...){char buf[256];va_list args;va_start(args,fmt);vsnprintf(buf,sizeof(buf),fmt,args);va_end(args);output+=buf;}
};
extern SerialMock Serial;
extern unsigned long testMillis;
inline unsigned long millis(){return testMillis;}
inline void delay(int ms){testMillis+=ms;}
