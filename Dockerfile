FROM python:3.11-slim

WORKDIR /app

# Copy project
COPY . /app

# Install dependencies (fallback to a small set if requirements.txt is absent)
RUN if [ -f requirements.txt ]; then \
      pip install --no-cache-dir -r requirements.txt; \
    else \
      pip install --no-cache-dir pandas scikit-learn streamlit requests numpy; \
    fi

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
