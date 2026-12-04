// Общий цвет «обложки» книги. Один и тот же для главной, каталога и страницы книги,
// чтобы одна книга везде выглядела одинаково. Цвет зависит только от product_id.

export const COVER_PALETTE = ['#2f5d50', '#8a3b2e', '#3b4a7a', '#6b4f2a', '#5a3d6e', '#2d6170'];

export function coverColor(productId: string): string {
  const n = [...productId].reduce((s, ch) => s * 31 + ch.charCodeAt(0), 7);
  return COVER_PALETTE[n % COVER_PALETTE.length];
}
