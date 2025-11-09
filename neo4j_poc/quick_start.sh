#!/bin/bash

# Quick Start Script for Neo4j POC
# This script helps you get started with the Neo4j proof of concept

set -e

echo "=================================================="
echo "Neo4j POC Quick Start"
echo "=================================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if .env exists
if [ ! -f .env ]; then
    echo ""
    echo "⚠️  No .env file found. Creating from template..."
    cp .env.example .env
    echo "✓ Created .env file"
    echo ""
    echo "📝 Please edit .env and set your Neo4j password:"
    echo "   NEO4J_PASSWORD=your_password_here"
    echo ""
    read -p "Press Enter after you've updated .env, or Ctrl+C to exit..."
fi

# Install dependencies
echo ""
echo "Installing Python dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# Check if Docker is available
echo ""
echo "Checking for Neo4j..."
if command -v docker &> /dev/null; then
    echo "✓ Docker found"
    echo ""
    read -p "Would you like to start Neo4j with Docker? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Check if container already exists
        if docker ps -a | grep -q neo4j-poc; then
            echo "Neo4j container already exists. Starting..."
            docker start neo4j-poc
        else
            echo "Starting Neo4j in Docker..."
            docker run -d \
                --name neo4j-poc \
                -p 7474:7474 -p 7687:7687 \
                -e NEO4J_AUTH=neo4j/password \
                neo4j:latest
            echo ""
            echo "⚠️  IMPORTANT: Default password is 'password'"
            echo "   Update your .env file to match: NEO4J_PASSWORD=password"
            echo "   Or change the Docker password and update .env accordingly"
        fi
        echo ""
        echo "✓ Neo4j is starting... (wait 10 seconds)"
        sleep 10
    fi
else
    echo "⚠️  Docker not found. Make sure Neo4j is running at bolt://localhost:7687"
fi

# Run the loader
echo ""
echo "=================================================="
echo "Loading data into Neo4j..."
echo "=================================================="
echo ""

python3 neo4j_loader.py

if [ $? -eq 0 ]; then
    echo ""
    echo "=================================================="
    echo "✅ SUCCESS! Neo4j POC is ready"
    echo "=================================================="
    echo ""
    echo "Next steps:"
    echo "1. Open Neo4j Browser: http://localhost:7474"
    echo "2. Login with: neo4j / password (or your configured password)"
    echo "3. Run example queries: python3 example_queries.py"
    echo ""
    echo "Try this query in Neo4j Browser:"
    echo "  MATCH (e:EventOfDefault) RETURN e LIMIT 25"
    echo ""
else
    echo ""
    echo "❌ Error loading data. Please check:"
    echo "1. Neo4j is running (http://localhost:7474)"
    echo "2. Password in .env matches Neo4j password"
    echo "3. Connection settings in .env are correct"
fi
