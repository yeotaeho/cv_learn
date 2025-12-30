import { NextRequest, NextResponse } from 'next/server';
import { writeFile, mkdir } from 'fs/promises';
import { join } from 'path';
import { existsSync } from 'fs';

export async function POST(request: NextRequest) {
    try {
        const formData = await request.formData();
        const files = formData.getAll('files') as File[];

        if (!files || files.length === 0) {
            return NextResponse.json(
                { error: '파일이 없습니다.' },
                { status: 400 }
            );
        }

        // cv.labzang.com/app/yolo 폴더 경로
        // 프로젝트 루트에서 상대 경로로 계산
        const yoloFolderPath = join(process.cwd(), '..', 'cv.labzang.com', 'app', 'yolo');

        // 폴더가 없으면 생성
        if (!existsSync(yoloFolderPath)) {
            await mkdir(yoloFolderPath, { recursive: true });
        }

        const savedFiles: string[] = [];

        for (const file of files) {
            const bytes = await file.arrayBuffer();
            const buffer = Buffer.from(bytes);

            // 파일명에 타임스탬프 추가하여 중복 방지
            const timestamp = Date.now();
            const originalName = file.name;
            const fileName = `${timestamp}_${originalName}`;
            const filePath = join(yoloFolderPath, fileName);

            await writeFile(filePath, buffer);
            savedFiles.push(fileName);
        }

        return NextResponse.json({
            success: true,
            message: `${savedFiles.length}개의 파일이 저장되었습니다.`,
            files: savedFiles,
        });
    } catch (error) {
        console.error('파일 저장 오류:', error);
        return NextResponse.json(
            { error: '파일 저장 중 오류가 발생했습니다.', details: String(error) },
            { status: 500 }
        );
    }
}

