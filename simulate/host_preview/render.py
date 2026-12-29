import sys, numpy as np
from PIL import Image
def load(binp='frames.bin', tp='frames_t.txt'):
    a = np.fromfile(binp, dtype=np.uint8); n = a.size // (64*128)
    fr = a[:n*64*128].reshape(n, 64, 128)
    ts = np.loadtxt(tp, dtype=int)
    return fr, ts
def img(fr, s=5):
    im = np.zeros((64, 128, 3), np.uint8); im[fr > 0] = (200, 235, 255); im[fr == 0] = (4, 8, 14)
    return Image.fromarray(im).resize((128*s, 64*s), Image.NEAREST)
def sheet(fr, idxs, cols=6, s=3, labels=None):
    w, h = 128*s, 64*s; rows = (len(idxs)+cols-1)//cols
    S = Image.new('RGB', (cols*(w+4), rows*(h+4)), (40, 40, 40))
    for k, i in enumerate(idxs): S.paste(img(fr[i], s), ((k % cols)*(w+4), (k//cols)*(h+4)))
    return S
if __name__ == '__main__':
    fr, ts = load(sys.argv[1], sys.argv[2]); out = sys.argv[3]
    dt = np.diff(ts); print('frames', len(fr), 'mean dt %.2f ms -> %.2f fps, min %d max %d' % (dt.mean(), 1000/dt.mean(), dt.min(), dt.max()))
    imgs = [img(f, 4) for f in fr]
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=1000/24, loop=0)
