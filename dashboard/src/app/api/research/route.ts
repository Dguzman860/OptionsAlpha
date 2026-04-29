import { NextRequest, NextResponse } from "next/server";

interface ParsedArticle {
  title: string;
  link: string;
  source: string;
  publishedAt: string;
  rationale: string;
}

export async function GET(req: NextRequest) {
  const { searchParams } = new URL(req.url);
  const rawQuery = (searchParams.get("query") || "stock options market news").trim();
  const query = rawQuery.replace(/\s+/g, " ").slice(0, 120);

  try {
    const rssUrl = `https://news.google.com/rss/search?q=${encodeURIComponent(query)}&hl=en-US&gl=US&ceid=US:en`;
    const res = await fetch(rssUrl, {
      headers: {
        "User-Agent": "AlphaDashboard/1.0",
      },
      cache: "no-store",
    });

    if (!res.ok) {
      throw new Error(`News feed request failed (${res.status})`);
    }

    const xml = await res.text();
    const articles = parseRssItems(xml).slice(0, 10);

    return NextResponse.json({ query, articles });
  } catch (error) {
    return NextResponse.json(
      {
        error:
          error instanceof Error ? error.message : "Unable to fetch market research",
      },
      { status: 500 },
    );
  }
}

function parseRssItems(xml: string): ParsedArticle[] {
  const itemMatches = xml.match(/<item>[\s\S]*?<\/item>/g) || [];

  return itemMatches
    .map((item) => {
      const title = decodeEntities(extractTag(item, "title"));
      const link = extractTag(item, "link");
      const pubDate = extractTag(item, "pubDate");
      const source = decodeEntities(extractSource(item));

      if (!title || !link) {
        return null;
      }

      const ageHours = hoursSince(pubDate);
      const rationale =
        ageHours <= 8
          ? "Fresh catalyst. Prioritize for opening thesis."
          : ageHours <= 24
            ? "Recent market context. Useful for directional confirmation."
            : "Background context. Use for trend validation.";

      return {
        title,
        link,
        source: source || "Unknown source",
        publishedAt: pubDate || "Unknown date",
        rationale,
      };
    })
    .filter((article): article is ParsedArticle => article !== null);
}

function extractTag(input: string, tag: string): string {
  const match = input.match(new RegExp(`<${tag}>([\\s\\S]*?)<\\/${tag}>`));
  return match?.[1]?.trim() || "";
}

function extractSource(input: string): string {
  const match = input.match(/<source[^>]*>([\s\S]*?)<\/source>/);
  return match?.[1]?.trim() || "";
}

function hoursSince(pubDate: string): number {
  const parsed = Date.parse(pubDate);
  if (Number.isNaN(parsed)) {
    return 999;
  }
  return Math.max(0, (Date.now() - parsed) / 3_600_000);
}

function decodeEntities(text: string): string {
  return text
    .replace(/<!\[CDATA\[(.*?)\]\]>/g, "$1")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}
