import { Component, signal, OnInit } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Navbar } from './components/General/navbar/navbar';
import { SettingsService } from './services/settings.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Navbar],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App implements OnInit {
  protected readonly title = signal('babelUI');

  constructor(private settingsService: SettingsService) {}

  ngOnInit(): void {
    // Settings service will auto-initialize and apply stored settings
  }
}
