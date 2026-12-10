// Страница «Корзина»: список книг + форма покупателя.
// Кнопка «Оформить заказ» создаёт заказ в базе (статус reserved, бронь 15 минут).

import { Component, HostListener, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ApiService, errorText } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';
import { CartService } from '../../services/cart.service';
import { CartLine, CustomerForm, PromoDiscount, SavedAddress } from '../../models';
import { LanguageService } from '../../services/language.service';

@Component({
  selector: 'app-cart',
  imports: [DecimalPipe, FormsModule, RouterLink],
  templateUrl: './cart.component.html',
})
export class CartComponent {
  private api = inject(ApiService);
  private router = inject(Router);
  private auth = inject(AuthService);
  cart = inject(CartService);
  language = inject(LanguageService);

  customer: CustomerForm = {
    full_name: '', email: '', phone: '', city: '', full_address: '', within_city: null, entrance: '', apartment: '',
    intercom_code: '', floor: '', delivery_method: 'delivery', save_address: false,
  };
  sending = signal(false);
  error = signal('');
  savedAddresses = signal<SavedAddress[]>([]);
  savedAddressMessage = signal('');
  selectedSavedAddressId: number | null = null;

  promoInput = '';
  promo = signal<PromoDiscount | null>(null); // применённый промокод
  promoError = signal('');

  constructor() {
    const user = this.auth.user();
    if (user) {
      this.customer.full_name = user.full_name;
      this.customer.email = user.email;
      this.loadSavedAddresses();
    }
  }

  emailChanged(): void {
    this.savedAddresses.set([]);
    this.selectedSavedAddressId = null;
    this.customer.saved_address_id = null;
    this.customer.save_address = false;
    this.customer.city = '';
    this.customer.full_address = '';
    this.customer.within_city = null;
    this.customer.entrance = '';
    this.customer.apartment = '';
    this.customer.intercom_code = '';
    this.customer.floor = '';
  }

  loadSavedAddresses(): void {
    this.savedAddressMessage.set('');
    this.selectedSavedAddressId = null;
    this.customer.saved_address_id = null;
    this.customer.save_address = false;
    const token = this.auth.user()?.token;
    if (!token) {
      this.savedAddresses.set([]);
      this.savedAddressMessage.set(this.language.tr('Log in with your account to use saved addresses.'));
      return;
    }
    if (!this.customer.email.trim()) return;
    this.api.getSavedAddresses(this.customer.email.trim(), token).subscribe({
      next: (addresses) => {
        this.savedAddresses.set(addresses);
        const preferred = addresses.find((address) => address.is_default) ?? addresses[0];
        if (preferred) this.useSavedAddress(preferred.address_id);
        else this.savedAddressMessage.set(this.language.tr('No saved addresses yet. You can choose to save the new address below.'));
      },
      error: () => {
        this.savedAddresses.set([]);
        this.savedAddressMessage.set('');
      },
    });
  }

  useSavedAddress(id: number | null): void {
    this.selectedSavedAddressId = id;
    this.customer.saved_address_id = id;
    this.customer.save_address = false;
    const address = this.savedAddresses().find((item) => item.address_id === id);
    if (!address) {
      this.customer.city = '';
      this.customer.full_address = '';
      this.customer.within_city = null;
      this.customer.entrance = '';
      this.customer.apartment = '';
      this.customer.intercom_code = '';
      this.customer.floor = '';
      return;
    }
    this.customer.city = address.city;
    this.customer.full_address = address.full_address;
    this.customer.within_city = address.within_city;
    this.customer.entrance = address.entrance;
    this.customer.apartment = address.apartment;
    this.customer.intercom_code = address.intercom_code;
    this.customer.floor = address.floor;
  }

  // Адрес, который покупатель хочет удалить: пока он задан, по центру экрана открыто окно подтверждения
  addressToDelete = signal<SavedAddress | null>(null);

  // Список сохранённых адресов (открывается стрелочкой)
  addressListOpen = signal(false);

  addressLabel(address: SavedAddress): string {
    return [address.city, address.full_address, address.apartment].filter(Boolean).join(', ');
  }

  selectedAddressLabel(): string {
    const address = this.savedAddresses().find((item) => item.address_id === this.selectedSavedAddressId);
    return address ? this.addressLabel(address) : this.language.tr('Enter a new address');
  }

  askDeleteAddress(address: SavedAddress): void {
    this.addressListOpen.set(false);
    this.addressToDelete.set(address);
  }

  @HostListener('document:keydown.escape')
  closeDeleteDialog(): void {
    this.addressToDelete.set(null);
    this.addressListOpen.set(false);
  }

  // Клик мимо списка адресов закрывает его
  @HostListener('document:click')
  closeAddressList(): void {
    this.addressListOpen.set(false);
  }

  // Убрать адрес из сохранённых. Старые заказы на этот адрес не меняются.
  deleteSavedAddress(): void {
    const address = this.addressToDelete();
    const token = this.auth.user()?.token;
    this.addressToDelete.set(null);
    if (!address || !token) return;
    this.api.deleteSavedAddress(address.address_id, token).subscribe({
      next: () => this.loadSavedAddresses(),
      error: () => this.savedAddressMessage.set(this.language.tr('Could not delete the address. Please try again.')),
    });
  }

  // Сохранить адрес можно только в свой аккаунт
  isOwnEmail(): boolean {
    const email = this.auth.user()?.email;
    return !!email && email.toLowerCase() === this.customer.email.trim().toLowerCase();
  }

  editAddress(): void {
    this.selectedSavedAddressId = null;
    this.customer.saved_address_id = null;
    this.customer.save_address = false;
  }

  change(line: CartLine, delta: number): void {
    const next = Math.min(line.quantity + delta, line.product.available);
    this.cart.setQuantity(line.product, next);
    // Сумма изменилась: скидку пересчитывает сервер
    if (this.promo() && this.cart.lines().length) this.applyPromo();
  }

  applyPromo(): void {
    this.promoError.set('');
    this.api.checkPromo(this.promoInput.trim(), this.cart.lines()).subscribe({
      next: (promo) => this.promo.set(promo),
      error: (err) => {
        this.promo.set(null);
        this.promoError.set(errorText(err));
      },
    });
  }

  removePromo(): void {
    this.promoInput = '';
    this.promo.set(null);
  }

  deliveryFee(): number {
    if (this.cart.total() > 10000) return 0; // то же правило, что в backend/shop/delivery.py
    return this.customer.within_city ? 1000 : 1500;
  }

  checkout(): void {
    this.sending.set(true);
    this.error.set('');
    // Код введён, но «Применить» не нажали: всё равно отправляем, чтобы скидка не потерялась
    const promoCode = this.promo()?.code ?? (this.promoError() ? '' : this.promoInput.trim());
    this.api.createOrder(this.customer, this.cart.lines(), this.auth.user()?.token, promoCode).subscribe({
      next: (order) => {
        this.cart.clear();
        this.router.navigate(['/orders', order.public_code]); // переходим к оплате по секретной ссылке
      },
      error: (err) => {
        this.error.set(this.language.tr(errorText(err)));
        this.sending.set(false);
      },
    });
  }
}
