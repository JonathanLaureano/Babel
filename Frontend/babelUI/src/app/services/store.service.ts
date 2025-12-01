import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface Product {
  id: number;
  name: string;
  description: string;
  tier: string;
  price_cents: number;
  is_active: boolean;
  paypal_plan_id: string;
}

export interface UserAccess {
  tier?: string;
  tiers: string[];
  tier_display?: string;
  granted_at?: string;
  expires_at?: string;
  cancelled_at?: string;
  is_cancelled?: boolean;
}

export interface PurchaseResponse {
  detail: string;
  tier: string;
  created: boolean;
  expires_at: string;
  action?: 'granted' | 'upgraded' | 'downgraded' | 'unchanged';
}

export interface CancelResponse {
  detail: string;
  tier: string;
  expires_at: string;
  cancelled_at: string;
}

export interface PayPalSubscriptionResponse {
  subscription_id: string;
  approval_url: string;
  status: string;
}

@Injectable({
  providedIn: 'root'
})
export class StoreService {
  private apiUrl = `${environment.apiUrl}/store`;

  constructor(private http: HttpClient) { }

  getProducts(): Observable<Product[]> {
    return this.http.get<Product[]>(`${this.apiUrl}/products/`);
  }

  getMyAccess(): Observable<UserAccess> {
    return this.http.get<UserAccess>(`${this.apiUrl}/me/access`);
  }

  simulatePurchase(tier: string): Observable<PurchaseResponse> {
    return this.http.post<PurchaseResponse>(`${this.apiUrl}/simulate-purchase`, { tier });
  }

  cancelSubscription(): Observable<CancelResponse> {
    return this.http.post<CancelResponse>(`${this.apiUrl}/me/cancel`, {});
  }

  createPayPalSubscription(productId: number, returnUrl: string, cancelUrl: string): Observable<PayPalSubscriptionResponse> {
    return this.http.post<PayPalSubscriptionResponse>(`${this.apiUrl}/paypal/create-subscription/`, {
      product_id: productId,
      return_url: returnUrl,
      cancel_url: cancelUrl
    });
  }

  activateSubscription(subscriptionId: string, productId: number): Observable<PurchaseResponse> {
    return this.http.post<PurchaseResponse>(`${this.apiUrl}/paypal/activate-subscription/`, {
      subscription_id: subscriptionId,
      product_id: productId
    });
  }
}
