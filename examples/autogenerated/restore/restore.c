/* Read exactly one 8-bit P5 image. All geometry uses original pixel centers. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned char Shade;
enum { tile = 96, steps = 60, bands = 4 };

static void reject(const char *reason) {
    fprintf(stderr, "%s\n", reason);
    exit(2);
}

static void *allocate(size_t count, size_t bytes) {
    void *data = calloc(count, bytes);
    if (!data) reject("allocation failed");
    return data;
}

static int smaller(int a, int b) { return a < b ? a : b; }
static int larger(int a, int b) { return a > b ? a : b; }

static int percentile(const int counts[256], int rank) {
    for (int i = 0; i < 256; i++)
        if ((rank -= counts[i]) <= 0) return i;
    return 255;
}

/* The schematic cleaner's local paper-minus-ink measure, with a second
   absolute darkness estimate so a black fill cannot bleach in its center. */
static Shade restore(int paper, int sample) {
    int deficit = larger(0, paper - sample - 12);
    int absolute = (larger(0, 160 - sample) * 255 + 80) / 160;
    int darkness = larger(absolute, (3 * deficit + 1) / 2);
    return (Shade)larger(0, 255 - darkness);
}

/* Use the brighter part of each tile. Limit the influence a solid engraving
   can have on the paper map. Interpolate between tile centers to avoid seams. */
static void level(Shade *image, int width, int height, int reference) {
    int columns = (width + tile - 1) / tile, rows = (height + tile - 1) / tile;
    int *paper = allocate(columns * rows, sizeof(int));
    for (int j = 0; j < rows; j++) for (int i = 0; i < columns; i++) {
        int counts[256] = {0}, count = 0;
        for (int y = j*tile; y < smaller(height, (j+1)*tile); y++)
            for (int x = i*tile; x < smaller(width, (i+1)*tile); x++) {
                counts[image[y*width+x]]++;
                count++;
            }
        paper[j*columns+i] = larger(reference - 24, percentile(counts, (count*7+9)/10));
    }
    for (int y = 0; y < height; y++) {
        int v = larger(0, y - tile/2), j = v/tile, b = v%tile;
        int lower = smaller(rows-1, j+1);
        for (int x = 0; x < width; x++) {
            int u = larger(0, x - tile/2), i = u/tile, a = u%tile;
            int right = smaller(columns-1, i+1);
            int top = paper[j*columns+i]*(tile-a) + paper[j*columns+right]*a;
            int base = paper[lower*columns+i]*(tile-a) + paper[lower*columns+right]*a;
            int background = (top*(tile-b) + base*b + tile*tile/2)/(tile*tile);
            image[y*width+x] = restore(background, image[y*width+x]);
        }
    }
    free(paper);
}

typedef struct { int x, y; } Point;

/* One vote per horizontal band. Exclude the gutter and reject profiles
   dominated by one rule. Each step represents 0.05 degrees. */
static int vote(const Shade *image, int width, int start, int end) {
    int stride = larger(1, width/900);
    int padding = width/12 + 4;
    int length = end-start + 2*padding;
    Point *ink = allocate((width/stride+1)*((end-start)/stride+1), sizeof(Point));
    int count = 0;
    for (int y = start; y < end; y += stride)
        for (int x = width/12; x < width-width/12; x += stride)
            if (image[y*width+x] < 125)
                ink[count++] = (Point){x-width/2, y-start+padding};
    int decision = 0;
    if (count > 500 && count < (end-start)*width/(3*stride*stride)) {
        int *profile = allocate(length, sizeof(int));
        int64_t best = 0, level_score = 0;
        int peak = 0, best_step = 0;
        for (int step = -steps; step <= steps; step++) {
            int slope = (int)lround(tan(step*0.05*acos(-1.0)/180.0)*65536);
            memset(profile, 0, length*sizeof(int));
            for (int index = 0; index < count; index++) {
                int row = (ink[index].y - (ink[index].x*slope)/65536) / (2*stride);
                profile[row]++;
            }
            int64_t score = 0;
            int highest = 0;
            for (int i = 0; i < length; i++) {
                score += (int64_t)profile[i]*profile[i];
                highest = larger(highest, profile[i]);
            }
            if (!step) level_score = score;
            if (score > best) { best = score; best_step = step; peak = highest; }
        }
        if (best*100 > level_score*103 && peak*8 < count && abs(best_step) < steps)
            decision = best_step;
        free(profile);
    }
    free(ink);
    return decision;
}

static int consensus(const int votes[bands]) {
    int largest = 0, choice = 0;
    for (int i = 0; i < bands; i++) {
        if (!votes[i]) continue;
        int supporting = 0, sum = 0;
        for (int j = 0; j < bands; j++)
            if (votes[j] && abs(votes[i]-votes[j]) <= 3) {
                supporting++;
                sum += votes[j];
            }
        if (supporting > largest) {
            largest = supporting;
            choice = (int)lround((double)sum/supporting);
        }
    }
    return largest >= 3 && abs(choice) >= 3 ? choice : 0;
}

static int sample(const Shade *image, int width, int height, int x, int y) {
    return x >= 0 && y >= 0 && x < width && y < height ? image[y*width+x] : 255;
}

static void emit(const Shade *image, int width, int height, int slope) {
    double angle = slope*0.05*acos(-1.0)/180.0;
    double c = cos(angle), s = sin(angle);
    int w = (int)ceil(width*c + height*fabs(s));
    int h = (int)ceil(height*c + width*fabs(s));
    printf("P5\n%d %d\n255\n", w, h);
    if (slope == 0) {
        if (fwrite(image, 1, width*height, stdout) != (size_t)width*height)
            reject("short write");
    } else for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        double dx = x - (w-1)*0.5, dy = y - (h-1)*0.5;
        double u = dx*c - dy*s + (width-1)*0.5, v = dx*s + dy*c + (height-1)*0.5;
        int i = (int)floor(u), j = (int)floor(v);
        double a = u-i, b = v-j;
        double top = (1-a)*sample(image,width,height,i,j) + a*sample(image,width,height,i+1,j);
        double bottom = (1-a)*sample(image,width,height,i,j+1) + a*sample(image,width,height,i+1,j+1);
        putchar((int)lround((1-b)*top + b*bottom));
    }
    if (fflush(stdout) || ferror(stdout)) reject("output failed");
}

/* A reviewed blank region must have a clear two-pixel rim. Reject an
   empty box or a box cutting through a line instead of silently erasing it. */
static int clear_spot(Shade *image, int w, int h, const char *region) {
    int x, y, width, height;
    char tail;
    if (sscanf(region,"%5d,%5d,%5d,%5d%c",&x,&y,&width,&height,&tail) != 4 ||
        x < 0 || y < 0 || width < 5 || height < 5 || width > 128 || height > 128 ||
        x+width > w || y+height > h) reject("invalid spot");
    int removed = 0, darkest = 255;
    for (int j=0; j<height; j++) for (int i=0; i<width; i++) {
        Shade *at = image + (y+j)*w + x+i;
        if ((i<2 || j<2 || i>=width-2 || j>=height-2) && *at < 205)
            reject("ink crosses spot boundary");
        darkest = smaller(darkest, *at);
        if (*at != 255) removed++;
        *at = 255;
    }
    if (darkest >= 195) reject("no dark spot");
    return removed;
}

int main(int argc, char **argv) {
    int compact = argc > 1 && !strcmp(argv[1],"--compact");
    if (compact) { argc--; argv++; }
    int hold = argc == 2 && !strcmp(argv[1],"--keep-angle");
    int spot = argc == 3 && !strcmp(argv[1],"--spot");
    if (argc > 1 && !hold && !spot)
        reject("usage: restore [--compact] [--keep-angle | --spot x,y,w,h] < source.pgm > result.pgm");
    int w, h, maximum;
    if (scanf("P5 %6d %6d %6d", &w, &h, &maximum) != 3 || maximum != 255 || getchar() != '\n' ||
        w < 1 || h < 1 || w > 16000 || h > 16000 || w*h > 40000000)
        reject("expected bounded P5 grayscale");
    Shade *image = allocate(w*h, 1);
    if (fread(image, 1, w*h, stdin) != (size_t)w*h || getchar() != EOF || ferror(stdin))
        reject("wrong raster length");
    int histogram[256] = {0};
    for (int i = 0; i < w*h; i++) histogram[image[i]]++;
    int paper = percentile(histogram, (w*h*8+9)/10);
    int votes[bands] = {0};
    if (paper >= 145) {
        level(image,w,h,paper);
        if (!hold) for (int i = 0; i < bands; i++)
            votes[i] = vote(image,w,i*h/bands,(i+1)*h/bands);
    }
    int removed = spot ? clear_spot(image,w,h,argv[2]) : 0;
    int slope = consensus(votes);
    fprintf(stderr, "%d\t%d,%d,%d,%d\t%.2f\t%s\n", paper,
            votes[0], votes[1], votes[2], votes[3], slope ? -0.05*slope : 0.0,
            paper < 145 ? "dark-original" : hold ? "locked" : slope ? "rotated" : "kept");
    if (spot) fprintf(stderr, "%d\n", removed);
    if (compact)
        for (int i=0; i<w*h; i++) image[i] = ((image[i]+8)/17)*17;
    emit(image,w,h,slope);
    free(image);
}
