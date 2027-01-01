// Compare one page of UTF-8 text at code point and whitespace-delimited word level.
#include <locale.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <wctype.h>

enum { limit = 16384 };
struct token { const wchar_t *start; int length; };
struct passage {
    wchar_t text[limit + 1];
    struct token letters[limit], words[limit];
    int characters, count;
};

static void read_passage(const char *path, struct passage *p) {
    FILE *input = fopen(path, "r");
    if (!input) { perror(path); exit(2); }
    int space = 0;
    wint_t ch;
    while ((ch = fgetwc(input)) != WEOF) {
        if (iswspace(ch)) { space = p->characters > 0; continue; }
        if (!ch || p->characters + space >= limit) {
            fprintf(stderr, "%s contains NUL or exceeds %d code points\n", path, limit);
            exit(2);
        }
        if (space) p->text[p->characters++] = L' ';
        if (space || !p->characters)
            p->words[p->count++].start = p->text + p->characters;
        p->words[p->count - 1].length++;
        p->text[p->characters++] = (wchar_t)ch;
        space = 0;
    }
    if (ferror(input) || fclose(input)) { perror(path); exit(2); }
    for (int i = 0; i < p->characters; i++)
        p->letters[i] = (struct token){p->text + i, 1};
}

static int minimum(int a, int b) { return a < b ? a : b; }

static int distance(const struct token *reference, int n, const struct token *ocr, int m) {
    int row[limit + 1];
    for (int j = 0; j <= n; j++) row[j] = j;
    for (int i = 0; i < m; i++) {
        int diagonal = row[0]++;
        for (int j = 1; j <= n; j++) {
            struct token a = reference[j - 1], b = ocr[i];
            int change = a.length != b.length || wmemcmp(a.start, b.start, a.length) != 0;
            int above = row[j];
            row[j] = minimum(diagonal + change, 1 + minimum(above, row[j - 1]));
            diagonal = above;
        }
    }
    return row[n];
}

int main(int argc, char **argv) {
    static struct passage ref, ocr;
    if (argc != 3 || !setlocale(LC_CTYPE, "C.UTF-8")) {
        fputs("Usage: score REFERENCE OCR (requires C.UTF-8)\n", stderr);
        return 2;
    }
    read_passage(argv[1], &ref);
    read_passage(argv[2], &ocr);
    if (!ref.count) { fputs("Empty reference\n", stderr); return 2; }
    int chars = distance(ref.letters, ref.characters, ocr.letters, ocr.characters);
    int words = distance(ref.words, ref.count, ocr.words, ocr.count);
    printf("%s\t%d\t%d\t%.6f\t%d\t%d\t%.6f\n", argv[2], chars, ref.characters,
           (double)chars / ref.characters, words, ref.count, (double)words / ref.count);
}
