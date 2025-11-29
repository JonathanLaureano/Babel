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

  simulatePurchase(tier: string): Observable<any> {
    return this.http.post(`${this.apiUrl}/simulate-purchase`, { tier });
  }

  cancelSubscription(): Observable<any> {
    return this.http.post(`${this.apiUrl}/me/cancel`, {});
  }
}
