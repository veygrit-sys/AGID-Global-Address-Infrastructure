/* Scan in grid coordinates (x east, y south). A center is inside by even/odd
 * parity. Every closed grid rectangle touched by any ring is separately masked,
 * including a horizontal edge, grid corner, hole or subpixel island. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

static int clamp(int n, int lo, int hi) {
    return n < lo ? lo : n > hi ? hi : n;
}

void scan_ring(const double *points, int n, int scale, int width, int height,
               int left, int top, int stride, uint8_t *crossings, uint8_t *edges) {
    double x0 = (points[0] + 180.) * scale, y0 = (90. - points[1]) * scale;
    for (int i = 1; i < n; i++) {
        double x1 = (points[2*i] + 180.) * scale, y1 = (90. - points[2*i+1]) * scale;
        double ymin = fmin(y0, y1), ymax = fmax(y0, y1);
        double slope = y0 == y1 ? 0. : (x1-x0)/(y1-y0);
        int first = clamp((int)ceil(ymin)-1, 0, height);
        int last = clamp((int)floor(ymax), -1, height-1);
        for (int y = first; y <= last; y++) {
            double xa = x0, xb = x1;
            if (y0 != y1) {
                xa = x0 + (fmax(y, ymin)-y0) * slope;
                xb = x0 + (fmin(y+1., ymax)-y0) * slope;
            }
            int xmin = clamp((int)ceil(fmin(xa, xb)-1e-9)-1, 0, width);
            int xmax = clamp((int)floor(fmax(xa, xb)+1e-9), -1, width-1);
            if (xmin <= xmax)
                memset(edges + (size_t)y*width + xmin, 1, (size_t)(xmax-xmin+1));
            if (y + 0.5 >= ymin && y + 0.5 < ymax) {
                int col = (int)ceil(x0 + (y+0.5-y0)*slope - 0.5);
                col = clamp(col - left, 0, stride);
                if (col < stride)
                    crossings[(size_t)(y-top)*stride + col] ^= 1;
            }
        }
        x0 = x1;
        y0 = y1;
    }
}

void paint_polygon(uint8_t *owners, int width, int top, int left, const uint8_t *crossings,
                   int rows, int stride, uint8_t code, int remove_overlaps) {
    for (int row = 0; row < rows; row++) {
        uint8_t inside = 0;
        uint8_t *out = owners + (size_t)(row+top)*width + left;
        const uint8_t *toggles = crossings + (size_t)row*stride;
        for (int x = 0; x < stride; x++) {
            inside ^= toggles[x];
            if (inside) out[x] = remove_overlaps && out[x] ? 255 : code;
        }
    }
}
