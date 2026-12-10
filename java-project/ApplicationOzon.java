package com.example.demo;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class ApplicationOzon {
    public static void main(String[] args) {
        SpringApplication.run(ApplicationOzon.class, args);
    }
}

//  curl.exe "http://localhost:8080/fbo/postings?periodFrom=2024-01-01&periodTo=2024-01-31&statusFilter=delivering" -H "Client-Id: your-client-id" -H "Api-Key: your-api-key"
//{"success":false,"message":"Ozon API temporary unavailable","timestamp":"2026-12-09T00:08:02.260094200+03:00","errors":[{"type":"ERROR","message":"Ozon API temporary unavailable"}]}
//PS C:\Users\Admin\Downloads\demo (1)>

//curl.exe "http://localhost:8080/fbo/postings?periodFrom=2024-01-01&periodTo=2024-03-01" -H "Client-Id: x" -H "Api-Key: y"

//}
//PS C:\Users\Admin\Downloads\demo (1)\demo> curl.exe "http://localhost:8080/fbo/postings?periodFrom=2024-01-01&periodTo=2024-03-01" -H "Client-Id: x" -H "Api-Key: y"
//{"success":false,"message":"Период не может превышать 30 дней","timestamp":"2026-12-09T00:26:59.016007300+03:00","errors":[{"type":"ERROR","message":"Период не может превышать 30 дней"}]}
//PS C:\Users\Admin\Downloads\demo (1)\demo>

//curl.exe "http://localhost:8080/fbo/postings?periodFrom=2024-03-01&periodTo=2024-01-01" -H "Client-Id: x" -H "Api-Key: y"

//curl.exe "http://localhost:8080/fbo/postings?periodFrom=2024-01-01&periodTo=2024-01-31&statusFilter=invalid" -H "Client-Id: x" -H "Api-Key: y"

//curl.exe "http://localhost:8080/fbo/postings?periodFrom=2024-01-01&periodTo=2024-01-31" -H "Client-Id: " -H "Api-Key: y"