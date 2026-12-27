type Face = "serif" | "sans" | "strong";
interface FaceFont {
  family: string;
  weight: number;
}
export declare function fontFiles(): string[];
export declare function assertFaces(faces: FaceFont[], files?: string[]): void;
export declare function makeMeasure(
  faces: Readonly<Record<Face, FaceFont>>,
): (word: string, face: Face) => number;
export declare function rasterize(svg: string): Uint8Array;
