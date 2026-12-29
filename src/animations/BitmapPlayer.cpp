#include "BitmapPlayer.h"
#include "../../Common.h"
#include <string.h>

uint8_t BitmapPlayer::_frameBuf[BitmapPlayer::FRAME_BUF_SIZE] = {0};
uint8_t BitmapPlayer::_wipeOutBuf[BitmapPlayer::FRAME_BUF_SIZE] = {0};
uint8_t BitmapPlayer::_wipeInBuf[BitmapPlayer::FRAME_BUF_SIZE] = {0};

static inline uint8_t Popcount8(uint8_t v) {
    uint8_t c = 0;
    while (v != 0) {
        v &= static_cast<uint8_t>(v - 1U);
        c++;
    }
    return c;
}

uint16_t BitmapPlayer::ComputeHammingDiff(const uint8_t* a, const uint8_t* b, uint16_t size) {
    uint16_t diff = 0;
    for (uint16_t i = 0; i < size; ++i) {
        uint8_t x = static_cast<uint8_t>(a[i] ^ b[i]);
        if (x != 0) {
            diff = static_cast<uint16_t>(diff + Popcount8(x));
        }
    }
    return diff;
}

void BitmapPlayer::ApplyEyelidMask(const uint8_t* src, uint8_t* dst, float closure) {
    if (closure <= 0.0f) {
        memcpy(dst, src, FRAME_BUF_SIZE);
        return;
    }
    if (closure > 1.0f) {
        closure = 1.0f;
    }

    // Center row is 32; leave a crisp 2-row horizontal closed-eye bar at full closure.
    const uint8_t halfGap = static_cast<uint8_t>((1.0f - closure) * 32.0f);
    const uint8_t topOpen = (halfGap > 32) ? 0 : static_cast<uint8_t>(32 - halfGap);
    const uint8_t botOpen = static_cast<uint8_t>(32 + halfGap);

    if (closure >= 0.99f) {
        memset(dst, 0, FRAME_BUF_SIZE);
        // Draw crisp centered closed-eye horizontal slits (left: x=26..56, right: x=72..102, y=31..33)
        for (uint8_t y = 31; y <= 33; ++y) {
            uint16_t row = static_cast<uint16_t>(y) * BYTES_PER_ROW;
            // Left eye slit: x = 24..55 (bytes 3..6)
            dst[row + 3] = 0xFC;
            dst[row + 4] = 0xFF;
            dst[row + 5] = 0xFF;
            dst[row + 6] = 0x3F;
            // Right eye slit: x = 72..103 (bytes 9..12)
            dst[row + 9] = 0xFC;
            dst[row + 10] = 0xFF;
            dst[row + 11] = 0xFF;
            dst[row + 12] = 0x3F;
        }
        return;
    }

    for (uint8_t y = 0; y < SCREEN_HEIGHT; ++y) {
        uint16_t row = static_cast<uint16_t>(y) * BYTES_PER_ROW;
        if (y < topOpen || y >= botOpen) {
            memset(&dst[row], 0, BYTES_PER_ROW);
        } else {
            memcpy(&dst[row], &src[row], BYTES_PER_ROW);
        }
    }
}

uint32_t BitmapPlayer::ComputeFrameIntervalUs() const {
    if (_current == nullptr || _current->fps == 0) {
        return 0;
    }
    uint32_t basePeriodUs = 1000000UL / static_cast<uint32_t>(_current->fps);
    float scaled = static_cast<float>(basePeriodUs) / _speedScale;
    if (scaled < static_cast<float>(MIN_FRAME_INTERVAL_US)) {
        return MIN_FRAME_INTERVAL_US;
    }
    return static_cast<uint32_t>(scaled);
}

bool BitmapPlayer::Play(const BitmapAnimSeq* seq, bool loopOverride, bool useOverride) {
    return TransitionTo(seq, false, loopOverride, useOverride);
}

bool BitmapPlayer::TransitionTo(const BitmapAnimSeq* seq, bool enableWipe, bool loopOverride, bool useOverride) {
    if (seq == nullptr || seq->frames == nullptr || seq->frameCount == 0) {
        Stop();
        return false;
    }

    bool targetLoop = useOverride ? loopOverride : seq->loop;

    // Adaptive blink-wipe transition when switching between visually distinct clips
    if (enableWipe && _adaptiveWipeEnabled && _hasOutgoingFrame) {
        const BitmapFrameDesc& firstDesc = seq->frames[0];
        if (firstDesc.data != nullptr && firstDesc.size > 0) {
            bool ok = DecodePackBits(firstDesc.data, firstDesc.size, _wipeInBuf, FRAME_BUF_SIZE);
            if (ok) {
                uint16_t diff = ComputeHammingDiff(_frameBuf, _wipeInBuf, FRAME_BUF_SIZE);
                LastHammingDiffPx = diff;
                if (diff >= _wipeThresholdPx) {
                    memcpy(_wipeOutBuf, _frameBuf, FRAME_BUF_SIZE);
                    _pendingSeq = seq;
                    _pendingLoop = targetLoop;
                    _current = seq;
                    _frameIndex = 0;
                    _loop = targetLoop;
                    _paused = false;
                    _playing = true;
                    _wipeStep = 0;
                    _state = STATE_WIPING_OUT;
                    _nextFrameUs = micros() + WIPE_FRAME_INTERVAL_US;
                    TransitionCount++;
                    return true;
                }
            }
        }
    }

    _current = seq;
    _pendingSeq = nullptr;
    _frameIndex = 0;
    _wipeStep = 0;
    _paused = false;
    _loop = targetLoop;
    _playing = true;
    _state = STATE_PLAYING;

    uint32_t intervalUs = ComputeFrameIntervalUs();
    _nextFrameUs = micros() + intervalUs;
    return true;
}

void BitmapPlayer::Stop() {
    _current = nullptr;
    _pendingSeq = nullptr;
    _frameIndex = 0;
    _wipeStep = 0;
    _nextFrameUs = 0;
    _playing = false;
    _paused = false;
    _loop = false;
    _state = STATE_IDLE;
}

bool BitmapPlayer::IsPlaying() const {
    return _playing && (_current != nullptr);
}

bool BitmapPlayer::IsTransitioning() const {
    return _state == STATE_WIPING_OUT || _state == STATE_WIPING_IN;
}

BitmapPlayer::ePlaybackState BitmapPlayer::GetState() const {
    return _state;
}

void BitmapPlayer::SetAdaptiveWipeEnabled(bool enabled) {
    _adaptiveWipeEnabled = enabled;
}

bool BitmapPlayer::IsAdaptiveWipeEnabled() const {
    return _adaptiveWipeEnabled;
}

void BitmapPlayer::SetWipeThresholdPx(uint16_t px) {
    _wipeThresholdPx = px;
}

uint16_t BitmapPlayer::GetWipeThresholdPx() const {
    return _wipeThresholdPx;
}

void BitmapPlayer::SetSpeedScale(float scale) {
    if (scale < MIN_SPEED_SCALE) {
        scale = MIN_SPEED_SCALE;
    } else if (scale > MAX_SPEED_SCALE) {
        scale = MAX_SPEED_SCALE;
    }
    _speedScale = scale;

    if (IsPlaying() && !_paused && !IsTransitioning()) {
        uint32_t intervalUs = ComputeFrameIntervalUs();
        if (intervalUs > 0) {
            uint32_t now = micros();
            if (static_cast<int32_t>(_nextFrameUs - now) > static_cast<int32_t>(intervalUs)) {
                _nextFrameUs = now + intervalUs;
            }
        }
    }
}

float BitmapPlayer::GetSpeedScale() const {
    return _speedScale;
}

void BitmapPlayer::SetPaused(bool paused) {
    if (_paused == paused) {
        return;
    }
    _paused = paused;
    if (_paused && IsPlaying()) {
        _state = STATE_PAUSED;
    } else if (!_paused && IsPlaying()) {
        _state = STATE_PLAYING;
        uint32_t intervalUs = ComputeFrameIntervalUs();
        _nextFrameUs = micros() + intervalUs;
    }
}

bool BitmapPlayer::IsPaused() const {
    return _paused;
}

float BitmapPlayer::GetProgress() const {
    if (_current == nullptr || _current->frameCount == 0) {
        return 0.0f;
    }
    if (_current->frameCount == 1) {
        return 1.0f;
    }
    float p = static_cast<float>(_frameIndex) / static_cast<float>(_current->frameCount - 1U);
    if (p < 0.0f) return 0.0f;
    if (p > 1.0f) return 1.0f;
    return p;
}

const uint8_t* BitmapPlayer::GetDecodedBuffer() const {
    return _frameBuf;
}

void BitmapPlayer::SetOnComplete(CompleteCallback cb) {
    _onComplete = cb;
}

bool BitmapPlayer::Update() {
    if (!IsPlaying()) {
        return false;
    }

    if (_paused || _current->frameCount == 0 || _current->fps == 0) {
        return true;
    }

    uint32_t frameIntervalUs = IsTransitioning() ? WIPE_FRAME_INTERVAL_US : ComputeFrameIntervalUs();
    if (frameIntervalUs == 0) {
        return true;
    }

    uint32_t now = micros();
    if (static_cast<int32_t>(now - _nextFrameUs) < 0) {
        return true;
    }

    // Advance target grid by exactly one frame period for drift-free pacing.
    _nextFrameUs += frameIntervalUs;
    if (static_cast<int32_t>(now - _nextFrameUs) >= 0) {
        uint32_t lateUs = static_cast<uint32_t>(now - _nextFrameUs);
        FramesDropped += 1U + (lateUs / frameIntervalUs);
        _nextFrameUs = now + frameIntervalUs;
    }

    // Handle adaptive blink-wipe state transitions
    if (_state == STATE_WIPING_OUT) {
        _wipeStep++;
        if (_wipeStep >= (WIPE_OUT_FRAMES + WIPE_HOLD_FRAMES)) {
            _state = STATE_WIPING_IN;
            _wipeStep = 0;
        }
        return true;
    }

    if (_state == STATE_WIPING_IN) {
        _wipeStep++;
        if (_wipeStep >= WIPE_IN_FRAMES) {
            _state = STATE_PLAYING;
            _pendingSeq = nullptr;
            _frameIndex = (_current->frameCount > 1) ? 1 : 0;
            _nextFrameUs = now + ComputeFrameIntervalUs();
        }
        return true;
    }

    if (_current->frameCount <= 1) {
        return true;
    }

    if (_loop) {
        _frameIndex = static_cast<uint16_t>((static_cast<uint32_t>(_frameIndex) + 1U) % _current->frameCount);
    } else {
        uint32_t nextIdx = static_cast<uint32_t>(_frameIndex) + 1U;
        if (nextIdx >= _current->frameCount) {
            _frameIndex = _current->frameCount - 1U;
            _playing = false;
            _state = STATE_COMPLETED;
            CompleteCallback cb = _onComplete;
            if (cb != nullptr) {
                cb();
            }
            return false;
        }
        _frameIndex = static_cast<uint16_t>(nextIdx);
    }

    return true;
}

bool BitmapPlayer::Render() {
    if (!IsPlaying()) {
        return false;
    }

    if (_state == STATE_WIPING_OUT) {
        // Ease-in quadratic eyelid close -> crisp 1-frame closed bar
        float closure = 1.0f;
        if (_wipeStep == 0) closure = 0.42f;
        else if (_wipeStep == 1) closure = 0.80f;
        else closure = 1.0f;
        ApplyEyelidMask(_wipeOutBuf, _frameBuf, closure);
        u8g2.drawXBMP(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, _frameBuf);
        return true;
    }

    if (_state == STATE_WIPING_IN) {
        // Ease-out cubic eyelid open revealing incoming frame 0
        float closure = (_wipeStep == 0) ? 0.62f : 0.24f;
        ApplyEyelidMask(_wipeInBuf, _frameBuf, closure);
        u8g2.drawXBMP(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, _frameBuf);
        return true;
    }

    if (_frameIndex >= _current->frameCount) {
        return false;
    }

    const BitmapFrameDesc& desc = _current->frames[_frameIndex];
    if (desc.data == nullptr || desc.size == 0) {
        return false;
    }

    uint32_t decodeStartUs = micros();
    bool ok = DecodePackBits(desc.data, desc.size, _frameBuf, FRAME_BUF_SIZE);
    LastDecodeUs = micros() - decodeStartUs;
    if (!ok) {
        return false;
    }

    _hasOutgoingFrame = true;
    FramesDecoded++;
    u8g2.drawXBMP(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, _frameBuf);
    return true;
}

uint16_t BitmapPlayer::GetFrameIndex() const {
    return _frameIndex;
}

const BitmapAnimSeq* BitmapPlayer::GetCurrent() const {
    return _current;
}

bool BitmapPlayer::DecodePackBits(const uint8_t* src, uint16_t srcSize, uint8_t* dst, uint16_t dstSize) {
    if (src == nullptr || dst == nullptr) {
        return false;
    }

    uint16_t srcIdx = 0;
    uint16_t dstIdx = 0;

    while (srcIdx < srcSize && dstIdx < dstSize) {
        uint8_t header = pgm_read_byte(&src[srcIdx++]);
        if (header < 128) {
            uint16_t count = static_cast<uint16_t>(header) + 1U;
            if (static_cast<uint32_t>(srcIdx) + count > srcSize ||
                static_cast<uint32_t>(dstIdx) + count > dstSize) {
                return false;
            }
            for (uint16_t i = 0; i < count; ++i) {
                dst[dstIdx++] = pgm_read_byte(&src[srcIdx++]);
            }
        } else {
            uint16_t count = 257U - static_cast<uint16_t>(header);
            if (srcIdx >= srcSize ||
                static_cast<uint32_t>(dstIdx) + count > dstSize) {
                return false;
            }
            uint8_t value = pgm_read_byte(&src[srcIdx++]);
            for (uint16_t i = 0; i < count; ++i) {
                dst[dstIdx++] = value;
            }
        }
    }

    return dstIdx == dstSize;
}
