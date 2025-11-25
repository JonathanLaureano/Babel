import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';

export interface UserSettings {
  theme: 'light' | 'dark';
  fontFamily: string;
  fontSize: 'small' | 'medium' | 'large';
}

@Injectable({
  providedIn: 'root'
})
export class SettingsService {
  private readonly STORAGE_KEY = 'user-settings';
  
  private defaultSettings: UserSettings = {
    theme: 'light',
    fontFamily: 'Georgia, serif',
    fontSize: 'medium'
  };

  private settingsSubject: BehaviorSubject<UserSettings>;
  public settings$: Observable<UserSettings>;

  constructor() {
    const storedSettings = this.loadSettings();
    this.settingsSubject = new BehaviorSubject<UserSettings>(storedSettings);
    this.settings$ = this.settingsSubject.asObservable();
    
    // Apply settings immediately on initialization
    this.applySettings(storedSettings);
  }

  private loadSettings(): UserSettings {
    try {
      const stored = localStorage.getItem(this.STORAGE_KEY);
      if (stored) {
        return { ...this.defaultSettings, ...JSON.parse(stored) };
      }
    } catch (error) {
      console.error('Error loading settings:', error);
    }
    return this.defaultSettings;
  }

  private saveSettings(settings: UserSettings): void {
    try {
      localStorage.setItem(this.STORAGE_KEY, JSON.stringify(settings));
    } catch (error) {
      console.error('Error saving settings:', error);
    }
  }

  getCurrentSettings(): UserSettings {
    return this.settingsSubject.value;
  }

  updateSettings(settings: Partial<UserSettings>): void {
    const currentSettings = this.getCurrentSettings();
    const newSettings = { ...currentSettings, ...settings };
    this.settingsSubject.next(newSettings);
    this.saveSettings(newSettings);
    this.applySettings(newSettings);
  }

  setTheme(theme: 'light' | 'dark'): void {
    this.updateSettings({ theme });
  }

  setFontFamily(fontFamily: string): void {
    this.updateSettings({ fontFamily });
  }

  setFontSize(fontSize: 'small' | 'medium' | 'large'): void {
    this.updateSettings({ fontSize });
  }

  private applySettings(settings: UserSettings): void {
    // Apply theme
    if (settings.theme === 'dark') {
      document.body.classList.add('dark-theme');
    } else {
      document.body.classList.remove('dark-theme');
    }

    // Apply font family
    document.documentElement.style.setProperty('--reading-font', settings.fontFamily);

    // Apply font size
    const fontSizeMap = {
      small: '0.9rem',
      medium: '1.1rem',
      large: '1.3rem'
    };
    document.documentElement.style.setProperty('--reading-font-size', fontSizeMap[settings.fontSize]);
  }

  resetSettings(): void {
    this.settingsSubject.next(this.defaultSettings);
    this.saveSettings(this.defaultSettings);
    this.applySettings(this.defaultSettings);
  }
}
