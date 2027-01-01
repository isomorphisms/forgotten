package remote

import (
	"context"
	"fmt"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

type noForgottenFetch struct{}

func (noForgottenFetch) RoundTrip(*http.Request) (*http.Response, error) {
	return nil, fmt.Errorf("offline test refused a network request")
}

// Use the pinned reader's real parser and navigation without a network fetch.
func TestForgottenOffline(t *testing.T) {
	read := func(env string) []byte {
		data, err := os.ReadFile(os.Getenv(env))
		if err != nil {
			t.Fatal(err)
		}
		return data
	}
	catalog, err := ParseCatalog(read("FORGOTTEN_CATALOG"))
	if err != nil {
		t.Fatal(err)
	}
	if len(catalog.Books) != 1 || catalog.Books[0].Format != "se-story" {
		t.Fatal("expected a single se-story edition")
	}
	book := &catalog.Books[0]
	source := read("FORGOTTEN_XHTML")
	if !verifyBlob(source, book.SourceBlob) {
		t.Fatal("wrong or oversized edition")
	}
	cache := Texts{CacheDir: filepath.Dir(os.Getenv("FORGOTTEN_CATALOG")),
		Client: &http.Client{Transport: noForgottenFetch{}}}
	doc, err := cache.load(context.Background(), book)
	if err != nil {
		t.Fatal(err)
	}
	if len(doc.units) == 0 {
		t.Fatal("no reading units")
	}
	after, turns := 0, 0
	for {
		page, ok := doc.next(after, usual)
		if !ok {
			break
		}
		if !doc.valid(page) || page.Start < after || strings.TrimSpace(doc.body[after:page.Start]) != "" {
			t.Fatal("invalid or discontinuous page at byte", after)
		}
		after = page.End
		turns++
	}
	if strings.TrimSpace(doc.body[after:]) != "" {
		t.Fatal("unread text after final passage")
	}
	t.Logf("%s: %d bytes, %d passages", book.ID, len(doc.body), turns)
}
