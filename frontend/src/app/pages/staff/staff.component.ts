// Панель сотрудника: продажи, доставка, склад и поддержка.
// Какие разделы прислать, решает Django по роли; страница показывает то, что пришло.

import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Router } from '@angular/router';
import { environment } from '../../../environments/environment';
import { DELIVERY_STEPS, DeliveryOrder, DeliveryStatus, StaffDashboard, deliveryLabel } from '../../models';
import { ApiService, errorText } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';
import { LanguageService } from '../../services/language.service';

@Component({
  selector: 'app-staff',
  imports: [DatePipe, DecimalPipe],
  templateUrl: './staff.component.html',
})
export class StaffComponent implements OnInit {
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private router = inject(Router);
  language = inject(LanguageService);

  readonly steps = DELIVERY_STEPS;
  readonly label = deliveryLabel;
  readonly adminUrl = environment.apiUrl.replace(/\/api$/, '/admin/');

  data = signal<StaffDashboard | null>(null);
  error = signal('');
  month = signal('');
  // Последние 12 месяцев (YYYY-MM). Свой список, а не input type="month": тот всегда на языке браузера
  readonly months = Array.from({ length: 12 }, (_, i) => {
    const now = new Date();
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
  });

  step = signal<DeliveryStatus>('processing');
  orders = signal<DeliveryOrder[]>([]);
  movingId = signal<number | null>(null);
  deliveryError = signal('');

  maxMonthRevenue = computed(() => Math.max(1, ...(this.data()?.sales?.by_month ?? []).map((m) => m.revenue)));
  maxCategoryRevenue = computed(() => Math.max(1, ...(this.data()?.sales?.categories ?? []).map((c) => c.revenue)));

  ngOnInit(): void {
    this.load(true);
  }

  private get token(): string {
    return this.auth.user()?.token ?? '';
  }

  load(withOrders = false): void {
    this.api.getStaffDashboard(this.token, this.month()).subscribe({
      next: (data) => {
        this.data.set(data);
        this.month.set(data.month);
        this.error.set('');
        if (withOrders && data.delivery) this.openStep(this.step());
      },
      error: (err) => this.fail(err, this.error),
    });
  }

  changeMonth(value: string): void {
    this.month.set(value);
    this.load();
  }

  openStep(step: DeliveryStatus): void {
    this.step.set(step);
    this.deliveryError.set('');
    this.api.getDeliveryOrders(this.token, step).subscribe({
      next: (list) => {
        if (this.step() === step) this.orders.set(list); // пока грузили, могли открыть другую вкладку
      },
      error: (err) => this.fail(err, this.deliveryError),
    });
  }

  move(order: DeliveryOrder): void {
    if (!order.next_status) return;
    this.movingId.set(order.order_id);
    this.deliveryError.set('');
    this.api.setDeliveryStatus(this.token, order.order_id, order.next_status).subscribe({
      next: () => {
        this.movingId.set(null);
        this.orders.update((list) => list.filter((o) => o.order_id !== order.order_id));
        this.load(); // обновить числа на вкладках
      },
      error: (err) => {
        this.movingId.set(null);
        this.fail(err, this.deliveryError);
      },
    });
  }

  moveLabel(order: DeliveryOrder): string {
    return this.language.tr(`Mark as ${deliveryLabel(order.next_status!).toLowerCase()}`);
  }

  books(order: DeliveryOrder): string {
    return order.books.map((b) => `${this.language.bookTitle(b.product_name)} × ${b.quantity}`).join(', ');
  }

  private fail(err: HttpErrorResponse, target: { set(value: string): void }): void {
    if (err.status === 401) {
      // Токен истёк или пароль сменили: просим войти заново
      this.auth.logout();
      this.router.navigate(['/login']);
      return;
    }
    target.set(errorText(err));
  }
}
