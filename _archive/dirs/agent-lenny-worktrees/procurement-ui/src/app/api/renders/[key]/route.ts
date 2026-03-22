import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

/**
 * GET /api/renders/[key]
 * 
 * Proxies render images from R2 storage.
 * Key format: creek-park-sewer, storey-lane-subdivision, spring-lake-village
 */
export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ key: string }> }
) {
  try {
    const { key } = await params;
    
    const { S3Client, GetObjectCommand } = await import("@aws-sdk/client-s3");
    
    const accountId = process.env.R2_ACCOUNT_ID;
    const accessKey = process.env.R2_ACCESS_KEY_ID;
    const secretKey = process.env.R2_SECRET_ACCESS_KEY;
    const bucket = process.env.R2_BUCKET_NAME || "buildbid-app";
    
    if (!accountId || !accessKey || !secretKey) {
      return NextResponse.json({ error: "Storage not configured" }, { status: 503 });
    }

    const s3 = new S3Client({
      region: "auto",
      endpoint: `https://${accountId}.r2.cloudflarestorage.com`,
      credentials: { accessKeyId: accessKey, secretAccessKey: secretKey },
    });

    const r2Key = `renders/${key}.png`;
    const command = new GetObjectCommand({ Bucket: bucket, Key: r2Key });
    const response = await s3.send(command);

    if (!response.Body) {
      return NextResponse.json({ error: "Render not found" }, { status: 404 });
    }

    const chunks: Uint8Array[] = [];
    const reader = response.Body as AsyncIterable<Uint8Array>;
    for await (const chunk of reader) {
      chunks.push(chunk);
    }
    const buffer = Buffer.concat(chunks);

    return new NextResponse(buffer, {
      headers: {
        "Content-Type": "image/png",
        "Cache-Control": "public, max-age=86400",
      },
    });
  } catch (error) {
    console.error("[Renders] Error:", error);
    return NextResponse.json({ error: "Render not found" }, { status: 404 });
  }
}
