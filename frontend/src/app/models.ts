// Интерфейсы описывают форму JSON, который присылает Django.
// Названия полей те же, что в таблицах Task 9.

export interface Product {
  product_id: string;      // P-1001
  product_name: string;
  author: string;
  description: string;
  page_count: number | null;
  edition_info: string;
  available_languages: string[];
  publication_year: number | null;
  genre: string;
  category_id: number | null;
  category_name: string | null;
  price: string;           // Django присылает DECIMAL как строку: "6500.00"
  stock_quantity: number;  // сколько на складе
  available: number;       // сколько можно купить (склад минус брони)
  last_updated: string;
  avg_rating: number | null; // средняя оценка 1–5, null — отзывов ещё нет
  review_count: number;      // сколько отзывов
  cover_url: string;         // /covers/P-1001.jpg или пусто
}

// Фильтры каталога. Пустое значение (null или '') = фильтр не применяется.
export interface ProductFilters {
  category_id: number | null;
  min_price: number | null;
  max_price: number | null;
  min_rating: number | null;
  ordering: '' | 'price' | '-price' | '-rating';
}

export interface Review {
  review_id: number;
  customer_name: string;
  rating: number;      // 1–5
  comment: string;
  created_at: string;
  updated_at: string;
  is_mine: boolean;    // true — этот отзыв написал тот, кто сейчас вошёл
}

export interface StoreReview {
  review_id: number;
  customer_name: string;
  rating: number;
  comment: string;
  created_at: string;
  updated_at: string;
  is_mine: boolean;
}

export interface Category {
  category_id: number;
  category_name: string;
  description: string;
}

export interface DeliveryAddress {
  city: string;
  full_address: string;
  within_city: boolean;
  entrance: string;
  apartment: string;
  intercom_code: string;
  floor: string;
}

export interface OrderItem {
  order_item_id: number;
  product_id: string;
  product_name: string;
  quantity: number;
  unit_price: string;
}

export interface Payment {
  payment_id: number;
  transaction_id: string;
  amount: string;
  status: 'success' | 'failed' | 'refunded';
  paid_at: string;
}

// Шаги доставки по порядку
export const DELIVERY_STEPS = ['processing', 'packed', 'shipped', 'delivered'] as const;
export type DeliveryStatus = (typeof DELIVERY_STEPS)[number];

// Английское название шага; на русский его переводит LanguageService
export function deliveryLabel(status: DeliveryStatus): string {
  return { processing: 'Being prepared', packed: 'Packed', shipped: 'On the way', delivered: 'Delivered' }[status];
}

export interface PromoDiscount {
  code: string;
  discount_percent: number;
  discount_amount: string;
}

// Панель сотрудника. Разделы необязательны: Django присылает только те, что положены роли
export interface StaffDashboard {
  role: string;
  month: string; // 2026-12
  sales?: {
    summary: { revenue: number; orders: number; books_sold: number; average_order: number };
    by_month: { month: string; revenue: number }[];
    categories: { category_name: string; units_sold: number; revenue: number }[];
    best_sellers: { product_id: string; product_name: string; copies_sold: number }[];
  };
  delivery?: Record<DeliveryStatus, number>;
  stock?: {
    low: { product_id: string; product_name: string; stock_quantity: number }[];
    waiting: { product_id: string; product_name: string; waiting: number }[];
  };
  tickets?: { open: number; overdue: number };
}

export interface DeliveryOrder {
  order_id: number;
  order_date: string;
  customer_name: string;
  phone: string;
  address: string;
  books: { product_name: string; quantity: number }[];
  total: string;
  delivery_status: DeliveryStatus;
  next_status: DeliveryStatus | null;
}

export interface Order {
  order_id: number;
  public_code: string; // секретный код заказа: по нему открывается страница заказа и оплата
  customer_id: number;
  customer_name: string;
  order_date: string;
  status: 'reserved' | 'paid' | 'cancelled';
  reserved_until: string;
  total: string;
  items: OrderItem[];
  payments: Payment[];
  delivery_method: 'delivery';
  address: DeliveryAddress | null;
  delivery_fee: number;
  promo_code: string | null;
  discount_amount: string;
  delivery_status: DeliveryStatus | null; // null — заказ не оплачен или отменён
  delivery_events: { status: DeliveryStatus; changed_at: string }[];
}

export type SupportTopic = 'refund' | 'delivery' | 'other';

// То, что Angular отправляет в POST /api/support/
export interface SupportRequest {
  order_code: string; // секретный код заказа: он доказывает, что заказ ваш, email не нужен
  topic: SupportTopic;
  message: string;
}

// Ответ Django: обращение создано
export interface SupportTicket {
  ticket_id: number;
  order_id: number;
  topic: SupportTopic;
  status: 'open' | 'in_progress' | 'closed';
  created_at: string;
}

// Обращение глазами покупателя: статус и ответ поддержки (GET /api/my-tickets/ и /api/orders/<код>/tickets/)
// Одно сообщение переписки по обращению: от покупателя или от поддержки
export interface TicketMessage {
  message_id: number;
  author: 'customer' | 'support';
  text: string;
  created_at: string;
}

export interface CustomerTicket {
  ticket_id: number;
  order_id: number;
  order_code: string;
  topic: SupportTopic;
  message: string;
  status: 'open' | 'in_progress' | 'closed';
  created_at: string;
  staff_reply: string; // последний ответ поддержки (пусто, пока поддержка не ответила)
  replied_at: string | null;
  messages: TicketMessage[]; // вся переписка по порядку
}

export interface CartLine {
  product: Product;
  quantity: number;
}

export interface CustomerForm {
  full_name: string;
  email: string;
  phone: string;
  city: string;
  full_address: string;
  within_city: boolean | null;
  entrance: string;
  apartment: string;
  intercom_code: string;
  floor: string;
  delivery_method: 'delivery';
  saved_address_id?: number | null;
  save_address?: boolean;
}

export interface SavedAddress {
  address_id: number;
  city: string;
  full_address: string;
  within_city: boolean;
  entrance: string;
  apartment: string;
  intercom_code: string;
  floor: string;
  is_default: boolean;
}

// Строка листа ожидания «Notify me» (таблица STOCK_REQUESTS).
// notified = true — книга вернулась на склад: это и есть уведомление для покупателя.
export interface StockRequestNotice {
  request_id: number;
  product_id: string;
  product_name: string;
  author: string;
  requested_at: string;
  notified: boolean;
  notified_at: string | null;
  is_read: boolean;
  in_stock: boolean;
}

// Подборка «For you» (GET /api/recommendations/)
export interface Recommendations {
  based_on: 'favorites' | 'activity' | 'top_rated'; // по чему подобраны книги
  categories: string[];
  books: Product[];
}

