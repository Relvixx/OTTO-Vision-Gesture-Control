#pragma once
#include <cstdlib>
#include <vector>
#define zero 0
struct Otto {
 int attached=0, centers=0, released=0, homes=0;
 int trims[4]={0,0,0,0};
 std::vector<char> motions; int cycles=0, period=0;
 void init(int a,int b,int c,int d,bool e,int f){if(a!=16||b!=13||c!=17||d!=14||e||f)std::abort();attached++;}
 void setTrims(int a,int b,int c,int d){trims[0]=a;trims[1]=b;trims[2]=c;trims[3]=d;}
 void _moveServos(int t,int p[]){if(t!=500) std::abort();for(int i=0;i<4;i++)if(p[i]!=90)std::abort();centers++;}
 void detachServos(){released++;}
 void home(){homes++;}
 void walk(int n,int t,int dir){cycles=n;period=t;motions.push_back(dir>0?'1':'2');}
 void turn(int n,int t,int dir){cycles=n;period=t;motions.push_back(dir>0?'3':'4');}
};
