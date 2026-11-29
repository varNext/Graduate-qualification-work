package com.example.demo.dto; // <-- Перенесли в service

import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Objects;
import java.util.stream.Collectors;

@Component
public class FboTransformer {

    public List<FboPosting> transformBatch(List<FboPosting> postings) {
        return postings.stream()
                .map(this::transformSingle)
                .filter(Objects::nonNull)
                .collect(Collectors.toList());
    }

    private FboPosting transformSingle(FboPosting posting) {

        if (posting.getPostingNumber() == null) {
            return null;
        }
        return posting;
    }
}