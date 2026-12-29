// Host u8g2 mock: 128x64 1-bit framebuffer with exact HLine/VLine/Pixel semantics
#pragma once
#include <Arduino.h>
#include <functional>
#define U8G2_R0 0
#define U8X8_PIN_NONE 255
#define MOCK_HAS_SCREEN 1
class U8G2Mock {
public:
  uint8_t fb[64][128]; uint8_t screen[64][128]; int color = 1;
  long mismatchPixels = 0, sendFull = 0, sendArea = 0, areaTiles = 0;
  std::function<void(const uint8_t(&)[64][128])> onSend;
  U8G2Mock(int=0,int=0,int=0,int=0){} 
  U8G2Mock(int,int,int,int,int){}
  void setI2CAddress(int){} void setBusClock(unsigned long){} void begin(){ clearBuffer(); memset(screen,0,sizeof screen); }
  void clearBuffer(){ memset(fb,0,sizeof fb); }
  void sendBuffer(){ memcpy(screen,fb,sizeof fb); sendFull++; check(); if(onSend) onSend(fb); }
  void updateDisplayArea(int tx,int ty,int tw,int th){
    for(int y=ty*8;y<(ty+th)*8&&y<64;y++) for(int x=tx*8;x<(tx+tw)*8&&x<128;x++) screen[y][x]=fb[y][x];
    sendArea++; areaTiles+=tw*th; check(); if(onSend) onSend(fb); }
  // what the physical panel shows must always equal the framebuffer after a send
  void check(){ for(int y=0;y<64;y++) for(int x=0;x<128;x++) if(screen[y][x]!=fb[y][x]) mismatchPixels++; }
  void setDrawColor(int c){ color=c; }
  void drawPixel(int x,int y){ if(x>=0&&x<128&&y>=0&&y<64) fb[y][x]=color; }
  void drawHLine(int x,int y,int w){ for(int i=0;i<w;i++) drawPixel(x+i,y); }
  void drawVLine(int x,int y,int h){ for(int i=0;i<h;i++) drawPixel(x,y+i); }
  void drawBox(int x,int y,int w,int h){ for(int j=0;j<h;j++) drawHLine(x,y+j,w); }
  void drawDisc(int x0,int y0,int r){ for(int y=-r;y<=r;y++) for(int x=-r;x<=r;x++) if(x*x+y*y<=r*r+r/2) drawPixel(x0+x,y0+y); }
  void drawCircle(int x0,int y0,int r){ for(int y=-r;y<=r;y++) for(int x=-r;x<=r;x++){ int d=x*x+y*y; if(d<=r*r+r && d>(r-1)*(r-1)+(r-1)) drawPixel(x0+x,y0+y);} }
  void drawTriangle(int x0,int y0,int x1,int y1,int x2,int y2){
    int minx=std::min({x0,x1,x2}),maxx=std::max({x0,x1,x2}),miny=std::min({y0,y1,y2}),maxy=std::max({y0,y1,y2});
    auto e=[](int ax,int ay,int bx,int by,int px,int py){return (bx-ax)*(py-ay)-(by-ay)*(px-ax);};
    for(int y=miny;y<=maxy;y++)for(int x=minx;x<=maxx;x++){int a=e(x0,y0,x1,y1,x,y),b=e(x1,y1,x2,y2,x,y),c=e(x2,y2,x0,y0,x,y);
      if((a>=0&&b>=0&&c>=0)||(a<=0&&b<=0&&c<=0)) drawPixel(x,y);} }
  void drawXBMP(int x,int y,int w,int h,const uint8_t* bitmap){
    if(!bitmap) return;
    int bpr=(w+7)/8;
    for(int j=0;j<h;j++) for(int i=0;i<w;i++){
      if(bitmap[j*bpr+(i>>3)] & (1<<(i&7))) drawPixel(x+i,y+j);
    }
  }
};
typedef U8G2Mock U8G2_SSD1306_128X64_NONAME_F_HW_I2C;
typedef U8G2Mock U8G2_SSD1306_128X64_NONAME_F_4W_HW_SPI;
