import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { environment } from '../../environments/environment';

export interface ChatMessage {
  message: string;
}

export interface ChatResponse {
  success: boolean;
  response: string;
  data?: any;
  parsed?: any;
  error?: string;
}

@Injectable({
  providedIn: 'root'
})
export class ChatbotService {
  private apiUrl = environment.apiUrl; // API URL from environment configuration

  constructor(private http: HttpClient) {
    // Allow override via window variable for runtime configuration
    const apiUrlEnv = (window as any).CHATBOT_API_URL;
    if (apiUrlEnv) {
      this.apiUrl = apiUrlEnv;
    }
  }

  /**
   * Send a chat message to the backend API
   */
  sendMessage(message: string): Observable<ChatResponse> {
    const headers = new HttpHeaders({
      'Content-Type': 'application/json'
    });

    return this.http.post<ChatResponse>(`${this.apiUrl}/chat`, { message }, { headers })
      .pipe(
        catchError(error => {
          console.error('Error sending message:', error);
          // If error has a response body, try to parse it
          if (error.error) {
            console.error('Error response body:', error.error);
          }
          return throwError(() => error);
        })
      );
  }

  /**
   * Check API health
   */
  checkHealth(): Observable<any> {
    return this.http.get(`${this.apiUrl}/health`)
      .pipe(
        catchError(error => {
          console.error('Health check failed:', error);
          return throwError(() => error);
        })
      );
  }

  /**
   * Get API information
   */
  getApiInfo(): Observable<any> {
    return this.http.get(`${this.apiUrl}/api/info`)
      .pipe(
        catchError(error => {
          console.error('Error getting API info:', error);
          return throwError(() => error);
        })
      );
  }
}

