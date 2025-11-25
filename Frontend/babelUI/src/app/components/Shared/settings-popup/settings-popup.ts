import { Component, EventEmitter, OnInit, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SettingsService, UserSettings } from '../../../services/settings.service';

@Component({
  selector: 'app-settings-popup',
  imports: [CommonModule, FormsModule],
  templateUrl: './settings-popup.html',
  styleUrl: './settings-popup.css',
  standalone: true,
})
export class SettingsPopupComponent implements OnInit {
  @Output() close = new EventEmitter<void>();

  settings: UserSettings = {
    theme: 'light',
    fontFamily: 'Georgia, serif',
    fontSize: 'medium'
  };

  fontOptions = [
    { value: 'Georgia, serif', label: 'Georgia (Serif)' },
    { value: '"Times New Roman", Times, serif', label: 'Times New Roman' },
    { value: '"Arial", sans-serif', label: 'Arial (Sans-serif)' },
    { value: '"Helvetica", sans-serif', label: 'Helvetica' },
    { value: '"Verdana", sans-serif', label: 'Verdana' },
    { value: '"Courier New", monospace', label: 'Courier New (Monospace)' },
    { value: '"Open Sans", sans-serif', label: 'Open Sans' }
  ];

  constructor(private settingsService: SettingsService) {}

  ngOnInit(): void {
    this.settings = this.settingsService.getCurrentSettings();
  }

  toggleTheme(): void {
    const newTheme = this.settings.theme === 'light' ? 'dark' : 'light';
    this.settings.theme = newTheme;
    this.settingsService.setTheme(newTheme);
  }

  onFontChange(): void {
    this.settingsService.setFontFamily(this.settings.fontFamily);
  }

  onFontSizeChange(size: 'small' | 'medium' | 'large'): void {
    this.settings.fontSize = size;
    this.settingsService.setFontSize(size);
  }

  resetSettings(): void {
    this.settingsService.resetSettings();
    this.settings = this.settingsService.getCurrentSettings();
  }

  closePopup(): void {
    this.close.emit();
  }

  onBackdropClick(event: MouseEvent): void {
    if ((event.target as HTMLElement).classList.contains('settings-backdrop')) {
      this.closePopup();
    }
  }
}
