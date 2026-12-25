// The four crayon drawings (Phase 6 Part A IMPLEMENTATION doc sections 5 and 14.1): things each story's child loves, never a
// child. Keyed by story id (demo/stories/). Drawn by Claude and picked by him, 2026-12-25. Drawing.tsx draws them.

export type Crayon = "wood" | "gold" | "blue" | "sage" | "ink" | "paper";

export interface Mark {
  /** A line, a colored-in shape with an outline, or a small solid dot. */
  kind: "line" | "shape" | "dot";
  color: Crayon;
  d: string;
}

export interface DrawingData {
  /** What a reader who cannot see it is told. */
  alt: string;
  marks: readonly Mark[];
}

export const STORY_IDS = ["all", "medullo", "osteo", "nb"] as const;
export type StoryId = (typeof STORY_IDS)[number];

export const DRAWINGS: Record<StoryId, DrawingData> = {
  // Nora
  all: {
    alt: "A drawing of a horse in the grass.",
    marks: [
      { kind: "shape", color: "wood", d: "M72 122C74 138 78 150 77 164L87 164C88 148 88 134 92 118Z" },
      {
        kind: "shape",
        color: "wood",
        d: "M120 118C122 134 121 150 119 164L129 164C132 148 134 134 136 114Z",
      },
      {
        kind: "shape",
        color: "wood",
        d: "M181 40C170 45 158 57 149 71C132 79 108 74 88 73C68 72 56 82 56 98C57 112 52 122 55 136L51 165L62 165L69 137C74 128 80 121 86 116C102 122 122 122 138 116C142 130 142 146 139 165L150 165C153 148 156 132 159 114C167 104 172 94 177 84C186 85 194 87 202 89C210 90 215 83 211 77C204 65 198 54 190 44L189 28Z",
      },
      {
        kind: "line",
        color: "ink",
        d: "M178 40C166 46 158 56 150 70M172 40C160 44 150 54 142 68M184 36C174 34 166 40 160 48",
      },
      {
        kind: "line",
        color: "ink",
        d: "M57 86C42 90 36 108 38 130M58 90C48 98 45 112 46 128M57 84C40 84 30 98 28 116",
      },
      { kind: "dot", color: "ink", d: "M185.8 58a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0Z" },
      { kind: "line", color: "ink", d: "M205 82C202 84 199 84 196 83" },
      {
        kind: "line",
        color: "sage",
        d: "M12 168C60 164 150 170 232 165M22 166l-3 -10M28 166l1 -12M34 166l5 -9M206 166l-4 -11M212 165l1 -13M218 165l5 -9",
      },
    ],
  },
  // Sam
  medullo: {
    alt: "A drawing of toy bricks and a baseball card.",
    marks: [
      { kind: "shape", color: "blue", d: "M30 104L84 84L138 104L84 126Z" },
      { kind: "shape", color: "blue", d: "M30 104L84 126L84 164L30 141Z" },
      { kind: "shape", color: "blue", d: "M138 104L84 126L84 164L138 141Z" },
      { kind: "shape", color: "blue", d: "M74 85v7a10 4.6 0 0 0 20 0v-7Z" },
      { kind: "shape", color: "blue", d: "M74 85a10 4.6 0 1 0 20 0a10 4.6 0 1 0 -20 0Z" },
      { kind: "shape", color: "blue", d: "M51 95v7a10 4.6 0 0 0 20 0v-7Z" },
      { kind: "shape", color: "blue", d: "M51 95a10 4.6 0 1 0 20 0a10 4.6 0 1 0 -20 0Z" },
      { kind: "shape", color: "blue", d: "M97 95v7a10 4.6 0 0 0 20 0v-7Z" },
      { kind: "shape", color: "blue", d: "M97 95a10 4.6 0 1 0 20 0a10 4.6 0 1 0 -20 0Z" },
      { kind: "shape", color: "blue", d: "M74 105v7a10 4.6 0 0 0 20 0v-7Z" },
      { kind: "shape", color: "blue", d: "M74 105a10 4.6 0 1 0 20 0a10 4.6 0 1 0 -20 0Z" },
      { kind: "shape", color: "gold", d: "M158 44L214 54L198 148L142 138Z" },
      { kind: "shape", color: "paper", d: "M164 53L206 60.500L194 128L152 121Z" },
      { kind: "shape", color: "paper", d: "M162 91a17 17 0 1 0 34 0a17 17 0 1 0 -34 0Z" },
      {
        kind: "line",
        color: "wood",
        d: "M168 78C174 86 173 98 165 104M190 78C184 86 185 98 193 104M171.500 84l-5 2M172.500 91l-6 0M170.500 98l-5 -2M186.500 84l5 2M185.500 91l6 0M187.500 98l5 -2",
      },
      { kind: "line", color: "ink", d: "M156 130L186 135.500" },
      { kind: "line", color: "ink", d: "M14 166C70 162 160 168 228 160" },
    ],
  },
  // Jess
  osteo: {
    alt: "A drawing of a dog wearing headphones, with a phone and a soccer ball.",
    marks: [
      { kind: "line", color: "ink", d: "M44 158C28 160 18 148 20 134" },
      {
        kind: "shape",
        color: "gold",
        d: "M74 60 C82 48 102 46 112 56 C118 62 122 68 132 70 C138 72 138 82 130 84 C124 86 118 86 113 88 C112 100 120 112 122 128 L124 160 L136 161 C138 168 132 170 112 169 L108 140 C102 150 98 156 96 162 L108 163 C110 170 104 171 64 170 C44 170 36 154 42 136 C48 118 68 108 72 90 C70 80 68 70 74 60 Z",
      },
      {
        kind: "shape",
        color: "wood",
        d: "M78 58 C66 60 60 76 64 92 C66 98 74 98 77 90 C80 80 84 70 84 60 Z",
      },
      { kind: "dot", color: "ink", d: "M103.7 66a2.3 2.3 0 1 0 4.6 0a2.3 2.3 0 1 0 -4.6 0Z" },
      { kind: "dot", color: "ink", d: "M130.4 74a3.6 3 0 1 0 7.2 0a3.6 3 0 1 0 -7.2 0Z" },
      { kind: "line", color: "ink", d: "M132 82C126 84 120 84 116 80" },
      { kind: "line", color: "blue", d: "M74 98C84 104 100 104 112 97" },
      { kind: "shape", color: "gold", d: "M90 107a4 4 0 1 0 8 0a4 4 0 1 0 -8 0Z" },
      { kind: "line", color: "blue", d: "M76 60C75 40 90 34 101 43" },
      { kind: "line", color: "blue", d: "M80 60C80 45 91 40 100 47" },
      { kind: "shape", color: "blue", d: "M68 71a9 12 0 1 0 18 0a9 12 0 1 0 -18 0Z" },
      { kind: "shape", color: "paper", d: "M182 141a26 26 0 1 0 52 0a26 26 0 1 0 -52 0Z" },
      { kind: "shape", color: "ink", d: "M208.0 131.5L217.1 138.1L213.6 148.7L202.4 148.7L198.9 138.1Z" },
      {
        kind: "line",
        color: "ink",
        d: "M208.0 131.5L208.0 122.8 M217.1 138.1L225.3 135.4 M213.6 148.7L218.7 155.7 M202.4 148.7L197.3 155.7 M198.9 138.1L190.7 135.4",
      },
      { kind: "shape", color: "ink", d: "M208.0 122.8L215.5 119.8L214.6 116.3L201.4 116.3L200.5 119.8Z" },
      { kind: "shape", color: "ink", d: "M225.3 135.4L230.5 141.6L233.5 139.6L229.5 127.1L225.9 127.3Z" },
      { kind: "shape", color: "ink", d: "M218.7 155.7L214.4 162.6L217.2 164.9L227.8 157.1L226.6 153.8Z" },
      { kind: "shape", color: "ink", d: "M197.3 155.7L189.4 153.8L188.2 157.1L198.8 164.9L201.6 162.6Z" },
      { kind: "shape", color: "ink", d: "M190.7 135.4L190.1 127.3L186.5 127.1L182.5 139.6L185.5 141.6Z" },
      { kind: "shape", color: "blue", d: "M146 117L172 110L185 163L160 169Z" },
      { kind: "shape", color: "paper", d: "M151.500 122L169.500 117L179 157L163 161Z" },
      { kind: "line", color: "wood", d: "M168 146L163 128C165 133 171 131 172 136" },
      { kind: "dot", color: "wood", d: "M161.1 147a3.4 2.8 0 1 0 6.8 0a3.4 2.8 0 1 0 -6.8 0Z" },
      { kind: "line", color: "blue", d: "M166 98V80L180 76V94" },
      { kind: "dot", color: "blue", d: "M159.8 98.5a3.2 2.6 0 1 0 6.4 0a3.2 2.6 0 1 0 -6.4 0Z" },
      { kind: "dot", color: "blue", d: "M173.8 94.5a3.2 2.6 0 1 0 6.4 0a3.2 2.6 0 1 0 -6.4 0Z" },
      { kind: "line", color: "wood", d: "M203 84V68" },
      { kind: "line", color: "wood", d: "M203 68C205 73 211 72 211 78" },
      { kind: "dot", color: "wood", d: "M196.8 84.5a3.2 2.6 0 1 0 6.4 0a3.2 2.6 0 1 0 -6.4 0Z" },
      { kind: "line", color: "sage", d: "M14 170C80 173 170 168 236 170" },
    ],
  },
  // Lily
  nb: {
    alt: "A drawing of a long-necked dinosaur among garden flowers.",
    marks: [
      { kind: "line", color: "sage", d: "M206 83C203 117 209 143 206 169" },
      { kind: "shape", color: "sage", d: "M206 143c6 -12 14 -14 20 -12c-2 8 -10 14 -20 12Z" },
      { kind: "shape", color: "wood", d: "M200.42 65.0a5.58 5.58 0 1 0 11.16 0a5.58 5.58 0 1 0 -11.16 0Z" },
      {
        kind: "shape",
        color: "wood",
        d: "M209.01999999999998 71.2a5.58 5.58 0 1 0 11.16 0a5.58 5.58 0 1 0 -11.16 0Z",
      },
      { kind: "shape", color: "wood", d: "M205.72 81.3a5.58 5.58 0 1 0 11.16 0a5.58 5.58 0 1 0 -11.16 0Z" },
      {
        kind: "shape",
        color: "wood",
        d: "M195.11999999999998 81.3a5.58 5.58 0 1 0 11.16 0a5.58 5.58 0 1 0 -11.16 0Z",
      },
      { kind: "shape", color: "wood", d: "M191.82 71.2a5.58 5.58 0 1 0 11.16 0a5.58 5.58 0 1 0 -11.16 0Z" },
      { kind: "shape", color: "gold", d: "M201.5 74a4.5 4.5 0 1 0 9.0 0a4.5 4.5 0 1 0 -9.0 0Z" },
      { kind: "line", color: "sage", d: "M20 112C17 135 23 153 20 170" },
      { kind: "shape", color: "sage", d: "M20 153c6 -12 14 -14 20 -12c-2 8 -10 14 -20 12Z" },
      { kind: "shape", color: "blue", d: "M15.04 96.0a4.96 4.96 0 1 0 9.92 0a4.96 4.96 0 1 0 -9.92 0Z" },
      { kind: "shape", color: "blue", d: "M22.64 101.5a4.96 4.96 0 1 0 9.92 0a4.96 4.96 0 1 0 -9.92 0Z" },
      { kind: "shape", color: "blue", d: "M19.74 110.5a4.96 4.96 0 1 0 9.92 0a4.96 4.96 0 1 0 -9.92 0Z" },
      { kind: "shape", color: "blue", d: "M10.34 110.5a4.96 4.96 0 1 0 9.92 0a4.96 4.96 0 1 0 -9.92 0Z" },
      { kind: "shape", color: "blue", d: "M7.44 101.5a4.96 4.96 0 1 0 9.92 0a4.96 4.96 0 1 0 -9.92 0Z" },
      { kind: "shape", color: "gold", d: "M16.0 104a4.0 4.0 0 1 0 8.0 0a4.0 4.0 0 1 0 -8.0 0Z" },
      {
        kind: "shape",
        color: "sage",
        d: "M34 52C28 40 40 28 54 32C68 36 68 56 73 74C79 94 96 86 118 80C150 72 172 90 186 110C198 126 212 132 230 128C216 146 194 146 178 138L179 166L163 166L160 142C144 148 124 148 110 142L109 166L93 166L90 134C70 122 60 94 55 64C48 66 37 62 34 52Z",
      },
      { kind: "dot", color: "ink", d: "M45.8 45a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0Z" },
      { kind: "line", color: "ink", d: "M37 55C42 58 48 57 52 54" },
      {
        kind: "line",
        color: "ink",
        d: "M112 94C114 98 119 98 121 94M134 90C136 94 141 94 143 90M154 98C156 102 161 102 163 98M126 108C128 112 133 112 135 108M147 114C149 118 154 118 156 114",
      },
      { kind: "line", color: "sage", d: "M136 145C133 154 139 161 136 168" },
      { kind: "shape", color: "sage", d: "M136 161c6 -12 14 -14 20 -12c-2 8 -10 14 -20 12Z" },
      { kind: "shape", color: "gold", d: "M131.66 131.0a4.34 4.34 0 1 0 8.68 0a4.34 4.34 0 1 0 -8.68 0Z" },
      {
        kind: "shape",
        color: "gold",
        d: "M138.35999999999999 135.8a4.34 4.34 0 1 0 8.68 0a4.34 4.34 0 1 0 -8.68 0Z",
      },
      { kind: "shape", color: "gold", d: "M135.76 143.7a4.34 4.34 0 1 0 8.68 0a4.34 4.34 0 1 0 -8.68 0Z" },
      { kind: "shape", color: "gold", d: "M127.56 143.7a4.34 4.34 0 1 0 8.68 0a4.34 4.34 0 1 0 -8.68 0Z" },
      {
        kind: "shape",
        color: "gold",
        d: "M124.96000000000001 135.8a4.34 4.34 0 1 0 8.68 0a4.34 4.34 0 1 0 -8.68 0Z",
      },
      { kind: "shape", color: "gold", d: "M132.5 138a3.5 3.5 0 1 0 7.0 0a3.5 3.5 0 1 0 -7.0 0Z" },
      { kind: "line", color: "sage", d: "M8 168C70 164 160 171 234 166" },
    ],
  },
};
