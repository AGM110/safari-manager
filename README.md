# 🦁 Safari Manager

## 📖 Overview
**Safari Manager** is a 2D top-down **simulation and management game** where players operate an African safari park.  
Your task is to manage animals, plants, tourists, and finances while ensuring the survival of wildlife and the enjoyment of visitors.  

The game combines **resource management**, **AI-based animal behavior**, and **strategic decision-making**.

---

## 🎮 Gameplay Features

### 🌍 Map & Environment
- Large scrollable map with **trees, bushes, grassy areas**, and **water sources**.  
- Players can place **plants, ponds, and roads** to expand the park.  
- Terrain objects (plants, lakes, paths) can be placed on a **grid system** while animals move **smoothly and continuously**.

### 🐾 Animals
- **Herbivores** eat grass, bushes, and trees.  
- **Carnivores** hunt herbivores.  
- All animals require **water** and **age naturally**.  
- Animals move in **groups**, reproduce, and display **realistic behaviors**:
  - Resting when full.
  - Seeking food/water when hungry or thirsty.
- Extinction of all animals results in **game over**.

### 🚙 Tourists & Jeeps
- Tourists arrive at the entrance and rent **jeeps** (up to 4 passengers each).  
- Jeeps travel along player-built **roads** from entrance → exit.  
- Tourists generate revenue based on the **variety of animals** they encounter.

### 💰 Economy & Capital
- Players start with an **initial capital**.  
- Revenue sources:
  - Selling animals.  
  - Tourism (jeep rentals).  
- Expenses include purchasing **plants, animals, roads, jeeps**, and more.  

### 🏆 Win / Lose Conditions
- **Win**: Maintain required thresholds (visitors, animals, capital) for  
  - 3 months (Easy), 6 months (Medium), or 12 months (Hard).  
- **Lose**: If the park goes bankrupt or all animals die.  

---

## 🛠️ Additional Subtasks Implemented
The project can be extended with extra complexity. Examples include:  
- **🗺️ Minimap** – Navigate a large scrollable map with a mini view.  
- **🔫 Poachers** – Randomly appear to hunt animals (visible only near tourists/rangers).  
- **👮 Rangers** – Can eliminate predators or poachers, but cost monthly wages.  
- **⛰️ Terrain Obstacles** – Hills and rivers affect animal pathfinding and survival.  

---

## ⚙️ Technologies Used
- **Python 3**  
- **Pygame** (2D rendering & game engine)  

---

## 🚀 How to Run
1. Clone this repository:
   ```bash
   git clone https://github.com/your-username/safari-manager.git
   cd safari-manager
