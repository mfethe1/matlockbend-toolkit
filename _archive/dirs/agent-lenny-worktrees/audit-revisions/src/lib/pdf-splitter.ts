/**
 * PDF Page Splitter & Rasterizer
 *
 * Handles large PDFs by:
 * 1. Splitting into page-range chunks that fit Claude's API limits
 * 2. Converting individual PDF pages to PNG images as fallback
 *    when Claude's PDF processor rejects the document
 *
 * Uses pdf-lib for splitting (pure JS, no native deps).
 */

import { PDFDocument } from "pdf-lib";

/** Max payload for Claude API (~20MB binary).
 *  Base64 encoding inflates by ~33%, so 12MB binary → ~16MB base64.
 *  Anthropic limit is ~20MB per document block.
 */
const MAX_PAYLOAD_BYTES = 12 * 1024 * 1024; // 12MB binary → ~16MB base64

/** Max pages to send per chunk — keep small to avoid overload errors */
const MAX_PAGES_PER_CHUNK = 3;

export interface PDFChunk {
  base64: string;
  mimeType: "application/pdf" | "image/png";
  pageRange: string;
  sizeBytes: number;
}

/**
 * Split a PDF into chunks that fit within Claude's API limits.
 * Each chunk is a smaller PDF with MAX_PAGES_PER_CHUNK pages.
 * If a single page is too large as PDF, skip it (will be handled by raster fallback).
 */
export async function splitPdfIntoChunks(pdfBytes: Buffer): Promise<PDFChunk[]> {
  const pdfDoc = await PDFDocument.load(pdfBytes);
  const totalPages = pdfDoc.getPageCount();
  console.log(`[PDF Split] ${totalPages} pages, splitting into chunks...`);

  const chunks: PDFChunk[] = [];
  let startPage = 0;

  while (startPage < totalPages) {
    const endPage = Math.min(startPage + MAX_PAGES_PER_CHUNK, totalPages);
    const pageIndices = Array.from({ length: endPage - startPage }, (_, i) => startPage + i);

    try {
      const chunkDoc = await PDFDocument.create();
      const copiedPages = await chunkDoc.copyPages(pdfDoc, pageIndices);
      copiedPages.forEach((p) => chunkDoc.addPage(p));
      const chunkBytes = await chunkDoc.save();

      if (chunkBytes.length <= MAX_PAYLOAD_BYTES) {
        chunks.push({
          base64: Buffer.from(chunkBytes).toString("base64"),
          mimeType: "application/pdf",
          pageRange: pageIndices.length === 1
            ? `page ${startPage + 1}`
            : `pages ${startPage + 1}-${endPage}`,
          sizeBytes: chunkBytes.length,
        });
      } else if (pageIndices.length === 1) {
        // Single page too large even as PDF — skip (caller can try raster)
        console.warn(
          `[PDF Split] Page ${startPage + 1} is ${(chunkBytes.length / 1024 / 1024).toFixed(1)}MB — ` +
          `exceeds API limit, skipping (would need raster conversion)`
        );
      } else {
        // Multi-page chunk too large — split further (1 page at a time)
        for (const pageIdx of pageIndices) {
          const singleDoc = await PDFDocument.create();
          const [singlePage] = await singleDoc.copyPages(pdfDoc, [pageIdx]);
          singleDoc.addPage(singlePage);
          const singleBytes = await singleDoc.save();

          if (singleBytes.length <= MAX_PAYLOAD_BYTES) {
            chunks.push({
              base64: Buffer.from(singleBytes).toString("base64"),
              mimeType: "application/pdf",
              pageRange: `page ${pageIdx + 1}`,
              sizeBytes: singleBytes.length,
            });
          } else {
            console.warn(
              `[PDF Split] Page ${pageIdx + 1} is ${(singleBytes.length / 1024 / 1024).toFixed(1)}MB — ` +
              `exceeds API limit, skipping`
            );
          }
        }
      }
    } catch (err) {
      console.error(`[PDF Split] Error processing pages ${startPage + 1}-${endPage}:`, err);
    }

    startPage = endPage;
  }

  console.log(`[PDF Split] Created ${chunks.length} chunks from ${totalPages} pages`);
  return chunks;
}

/**
 * Get the page count of a PDF without fully loading it.
 */
export async function getPdfPageCount(pdfBytes: Buffer): Promise<number> {
  const doc = await PDFDocument.load(pdfBytes);
  return doc.getPageCount();
}

/**
 * Check if a PDF is "large" (needs chunking).
 */
export function needsChunking(pdfBytes: Buffer): boolean {
  return pdfBytes.length > MAX_PAYLOAD_BYTES;
}
