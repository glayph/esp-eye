#ifndef _BITMAPPLAYER_h
#define _BITMAPPLAYER_h

#include <Arduino.h>
#include "BitmapTypes.h"

class BitmapPlayer {
public:
    using CompleteCallback = void (*)();

    enum ePlaybackState : uint8_t {
        STATE_IDLE = 0,
        STATE_PLAYING,
        STATE_WIPING_OUT,
        STATE_WIPING_IN,
        STATE_PAUSED,
        STATE_COMPLETED
    };

    uint32_t LastDecodeUs = 0;
    uint32_t FramesDecoded = 0;
    uint32_t FramesDropped = 0;
    uint32_t TransitionCount = 0;
    uint16_t LastHammingDiffPx = 0;

    bool Play(const BitmapAnimSeq* seq, bool loopOverride = false, bool useOverride = false);
    bool TransitionTo(const BitmapAnimSeq* seq, bool enableWipe = true, bool loopOverride = false, bool useOverride = false);
    void Stop();
    bool IsPlaying() const;
    bool IsTransitioning() const;
    ePlaybackState GetState() const;
    bool Update();
    bool Render();

    void SetSpeedScale(float scale);
    float GetSpeedScale() const;
    void SetPaused(bool paused);
    bool IsPaused() const;
    float GetProgress() const;
    const uint8_t* GetDecodedBuffer() const;
    void SetOnComplete(CompleteCallback cb);

    void SetAdaptiveWipeEnabled(bool enabled);
    bool IsAdaptiveWipeEnabled() const;
    void SetWipeThresholdPx(uint16_t px);
    uint16_t GetWipeThresholdPx() const;

    uint16_t GetFrameIndex() const;
    const BitmapAnimSeq* GetCurrent() const;

private:
    static constexpr uint16_t FRAME_BUF_SIZE = 1024;
    static constexpr uint8_t SCREEN_WIDTH = 128;
    static constexpr uint8_t SCREEN_HEIGHT = 64;
    static constexpr uint8_t BYTES_PER_ROW = 16; // 128 / 8
    static constexpr float MIN_SPEED_SCALE = 0.25f;
    static constexpr float MAX_SPEED_SCALE = 3.0f;
    static constexpr uint32_t MIN_FRAME_INTERVAL_US = 1000UL;
    static constexpr uint32_t WIPE_FRAME_INTERVAL_US = 41666UL; // 24 FPS (~208 ms total 5-frame wipe)
    static constexpr uint8_t WIPE_OUT_FRAMES = 2; // closing eyelids over outgoing frame
    static constexpr uint8_t WIPE_HOLD_FRAMES = 1; // crisp closed bar swap frame
    static constexpr uint8_t WIPE_IN_FRAMES = 2;  // opening eyelids revealing incoming frame

    static uint8_t _frameBuf[FRAME_BUF_SIZE];
    static uint8_t _wipeOutBuf[FRAME_BUF_SIZE];
    static uint8_t _wipeInBuf[FRAME_BUF_SIZE];

    const BitmapAnimSeq* _current = nullptr;
    const BitmapAnimSeq* _pendingSeq = nullptr;
    bool _pendingLoop = false;
    bool _hasOutgoingFrame = false;

    ePlaybackState _state = STATE_IDLE;
    uint16_t _frameIndex = 0;
    uint8_t _wipeStep = 0;
    uint32_t _nextFrameUs = 0;
    float _speedScale = 1.0f;
    bool _playing = false;
    bool _paused = false;
    bool _loop = false;
    bool _adaptiveWipeEnabled = false;
    uint16_t _wipeThresholdPx = 600;
    CompleteCallback _onComplete = nullptr;

    uint32_t ComputeFrameIntervalUs() const;
    static bool DecodePackBits(const uint8_t* src, uint16_t srcSize, uint8_t* dst, uint16_t dstSize);
    static uint16_t ComputeHammingDiff(const uint8_t* a, const uint8_t* b, uint16_t size);
    static void ApplyEyelidMask(const uint8_t* src, uint8_t* dst, float closure);
};

#endif
