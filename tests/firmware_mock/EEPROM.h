#pragma once
#include <stdint.h>
struct EEPROMMock {
 uint8_t raw[4]={3,254,255,0};
 uint8_t working[4]={0,0,0,0};
 int writes=0, commits=0; bool commitOK=true, beginOK=true;
 bool begin(int n){if(n!=512||!beginOK)return false;for(int i=0;i<4;i++)working[i]=raw[i];return true;}
 uint8_t read(int i){return working[i];}
 void write(int i,uint8_t b){working[i]=b;writes++;}
 bool commit(){commits++;if(!commitOK)return false;for(int i=0;i<4;i++)raw[i]=working[i];return true;}
};
extern EEPROMMock EEPROM;
