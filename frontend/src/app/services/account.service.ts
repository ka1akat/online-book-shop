// AccountService — личные списки покупателя, который вошёл: лист ожидания (уведомления) и избранное.
// Их нужно знать сразу на нескольких страницах (счётчик в меню, кнопки на странице книги),
// поэтому они хранятся здесь, а не в одном компоненте.

import { Injectable, computed, effect, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { Product, StockRequestNotice } from '../models';
import { ApiService } from './api.service';
import { AuthService } from './auth.service';

@Injectable({ providedIn: 'root' })
export class AccountService {
  private api = inject(ApiService);
  private auth = inject(AuthService);

  notifications = signal<StockRequestNotice[]>([]);
  wishlist = signal<Product[]>([]);
  avatar = signal(''); // фото покупателя (data URL); пусто — показываем первую букву имени

  // Книги вернулись, а покупатель ещё не открыл уведомления — число в меню
  unreadCount = computed(() => this.notifications().filter((n) => n.notified && !n.is_read).length);
  private wishlistIds = computed(() => new Set(this.wishlist().map((p) => p.product_id)));

  constructor() {
    // Вошёл — загружаем списки; вышел — очищаем, чтобы следующий человек не увидел чужое
    effect(() => {
      // У сотрудника без почты нет покупательских списков
      if (this.auth.user()?.token && this.auth.user()?.email) {
        this.refresh();
      } else {
        this.notifications.set([]);
        this.wishlist.set([]);
        this.avatar.set('');
      }
    });
  }

  refresh(): void {
    const token = this.auth.user()?.token;
    if (!token || !this.auth.user()?.email) return;
    this.api.getNotifications(token).subscribe({ next: (list) => this.notifications.set(list), error: () => {} });
    this.api.getWishlist(token).subscribe({ next: (list) => this.wishlist.set(list), error: () => {} });
    this.api.getAvatar(token).subscribe({ next: (r) => this.avatar.set(r.avatar), error: () => {} });
  }

  // ---------- Фото покупателя ----------

  // Уменьшаем фото в браузере до квадрата 256×256 (JPEG), чтобы оно было маленьким и быстро грузилось
  async setAvatarFromFile(file: File): Promise<void> {
    const token = this.auth.user()?.token;
    if (!token) throw new Error('Please log in to change your photo.');
    if (!file.type.startsWith('image/')) throw new Error('Please choose an image file.');
    const dataUrl = await resizeToSquare(file, 256);
    await new Promise<void>((resolve, reject) =>
      this.api.saveAvatar(dataUrl, token).subscribe({
        next: (r) => { this.avatar.set(r.avatar); resolve(); },
        error: () => reject(new Error('Could not save the photo. Try again.')),
      }),
    );
  }

  removeAvatar(): void {
    const token = this.auth.user()?.token;
    if (!token) return;
    this.api.deleteAvatar(token).subscribe({ next: () => this.avatar.set(''), error: () => {} });
  }

  // ---------- Лист ожидания ----------

  waitingFor(productId: string): StockRequestNotice | null {
    return this.notifications().find((n) => n.product_id === productId) ?? null;
  }

  notifyMe(productId: string, email = ''): Observable<StockRequestNotice> {
    return this.api.notifyMe(productId, email, this.auth.user()?.token).pipe(
      tap((notice) => {
        if (!this.auth.user()?.token) return; // гостю список не показываем
        this.notifications.update((list) => [notice, ...list.filter((n) => n.product_id !== productId)]);
      }),
    );
  }

  stopWaiting(productId: string): Observable<void> {
    return this.api.stopWaiting(productId, this.auth.user()?.token ?? '').pipe(
      tap(() => this.notifications.update((list) => list.filter((n) => n.product_id !== productId))),
    );
  }

  markAllRead(): void {
    const token = this.auth.user()?.token;
    if (!token || this.unreadCount() === 0) return;
    this.api.markNotificationsRead(token).subscribe({
      next: () => this.notifications.update((list) => list.map((n) => (n.notified ? { ...n, is_read: true } : n))),
      error: () => {},
    });
  }

  // ---------- Избранное ----------

  inWishlist(productId: string): boolean {
    return this.wishlistIds().has(productId);
  }

  toggleWishlist(product: Product): Observable<unknown> {
    const token = this.auth.user()?.token ?? '';
    if (this.inWishlist(product.product_id)) {
      return this.api.removeFromWishlist(product.product_id, token).pipe(
        tap(() => this.wishlist.update((list) => list.filter((p) => p.product_id !== product.product_id))),
      );
    }
    return this.api.addToWishlist(product.product_id, token).pipe(
      tap(() => this.wishlist.update((list) => [product, ...list])),
    );
  }
}

// Обрезает картинку по центру до квадрата и уменьшает до size×size — получается JPEG data URL
function resizeToSquare(file: File, size: number): Promise<string> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const side = Math.min(img.naturalWidth, img.naturalHeight);
      const canvas = document.createElement('canvas');
      canvas.width = size;
      canvas.height = size;
      const ctx = canvas.getContext('2d');
      if (!ctx) { URL.revokeObjectURL(url); reject(new Error('Could not read the photo.')); return; }
      ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, size, size);
      URL.revokeObjectURL(url);
      resolve(canvas.toDataURL('image/jpeg', 0.85));
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('Could not read the photo.')); };
    img.src = url;
  });
}
