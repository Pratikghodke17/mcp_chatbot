import { Component, OnInit, ViewChild, ElementRef, AfterViewChecked } from '@angular/core';
import { ChatbotService, ChatResponse } from '../../services/chatbot.service';

interface Message {
  text: string;
  sender: 'user' | 'bot';
  timestamp: Date;
  error?: boolean;
}

@Component({
  selector: 'app-chat',
  templateUrl: './chat.component.html',
  styleUrls: ['./chat.component.css']
})
export class ChatComponent implements OnInit, AfterViewChecked {
  @ViewChild('messagesContainer') private messagesContainer!: ElementRef;
  @ViewChild('messageInput') private messageInput!: ElementRef;

  messages: Message[] = [];
  userMessage: string = '';
  isLoading: boolean = false;
  isConnected: boolean = false;
  apiUrl: string = 'http://10.142.124.206:5000'; // Display only, actual URL is in service

  constructor(private chatbotService: ChatbotService) {}

  ngOnInit() {
    this.checkConnection();
    // Add welcome message
    this.addBotMessage('Welcome to Chatbot! 👋\n\nYou can ask questions like:\n• "list all chargeplan"\n• "show me all mapping tables"\n• "get chargelogic"\n• "search for chargeplan ABC123"');
  }

  ngAfterViewChecked() {
    this.scrollToBottom();
  }

  checkConnection() {
    this.chatbotService.checkHealth().subscribe({
      next: () => {
        this.isConnected = true;
      },
      error: () => {
        this.isConnected = false;
        this.addBotMessage('⚠️ Cannot connect to the API server. Please make sure the Flask API is running on ' + this.apiUrl, true);
      }
    });
  }

  sendMessage() {
    if (!this.userMessage.trim() || this.isLoading) {
      return;
    }

    const messageText = this.userMessage.trim();
    this.userMessage = '';
    this.addUserMessage(messageText);
    this.isLoading = true;

    this.chatbotService.sendMessage(messageText).subscribe({
      next: (response: ChatResponse) => {
        this.isLoading = false;
        console.log('API Response:', response);
        
        if (response.success !== false) {
          // Success case - show the response
          this.addBotMessage(response.response || 'No response received');
        } else {
          // API returned success: false
          const errorMsg = response.error || response.response || 'An error occurred';
          this.addBotMessage(`❌ Error: ${errorMsg}`, true);
        }
      },
      error: (error) => {
        this.isLoading = false;
        let errorMessage = '❌ Failed to send message. ';
        
        // Handle different error types
        if (error.status === 0) {
          errorMessage += 'Cannot connect to the API server. Please make sure the Flask API is running on ' + this.apiUrl;
        } else if (error.status === 404) {
          errorMessage += 'API endpoint not found. Please check the API URL.';
        } else if (error.status === 500) {
          errorMessage += 'Server error occurred.';
        } else if (error.error) {
          // Try to extract error message from response
          if (error.error.error) {
            errorMessage += error.error.error;
          } else if (error.error.message) {
            errorMessage += error.error.message;
          } else if (typeof error.error === 'string') {
            errorMessage += error.error;
          } else {
            errorMessage += `HTTP ${error.status}: ${error.statusText || 'Unknown error'}`;
          }
        } else {
          errorMessage += error.message || `HTTP ${error.status || 'Unknown'}: ${error.statusText || 'Unknown error'}`;
        }
        
        // Log full error for debugging
        console.error('Full error details:', error);
        this.addBotMessage(errorMessage, true);
      }
    });
  }

  onKeyPress(event: KeyboardEvent) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.sendMessage();
    }
  }

  addUserMessage(text: string) {
    this.messages.push({
      text,
      sender: 'user',
      timestamp: new Date()
    });
  }

  addBotMessage(text: string, isError: boolean = false) {
    this.messages.push({
      text,
      sender: 'bot',
      timestamp: new Date(),
      error: isError
    });
  }

  scrollToBottom() {
    try {
      if (this.messagesContainer) {
        this.messagesContainer.nativeElement.scrollTop = 
          this.messagesContainer.nativeElement.scrollHeight;
      }
    } catch (err) {
      // Ignore scroll errors
    }
  }

  formatMessage(text: string): string {
    // Convert newlines to <br> tags
    return text.replace(/\n/g, '<br>');
  }
}

