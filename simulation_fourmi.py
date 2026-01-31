import sys
import math
import random
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton, QHBoxLayout, QSlider, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush
from PyQt6.QtCore import QTimer, Qt, QPointF

# --- CONSTANTES ---
TOOL_WALL = "WALL"
TOOL_NEST = "NEST"
TOOL_FOOD = "FOOD"

class Pheromone:
    def __init__(self, x, y):
        self.pos = QPointF(x, y)
        self.intensity = 1.0

    def evaporate(self, rate):
        self.intensity -= rate

class Ant:
    def __init__(self, x, y):
        self.pos = QPointF(x, y)
        self.home_pos = QPointF(x, y) # La fourmi mémorise son nid
        self.angle = random.uniform(0, 2 * math.pi)
        self.has_food = False
        self.vision_range = 40.0
        self.sensibility = 0.2
        self.max_endurance = 800  
        self.endurance = self.max_endurance

    def move(self, width, height, walls, pheromones, speed):
        if not self.has_food:
            self.endurance -= 1
        
        # LOGIQUE DE DIRECTION
        if self.has_food:
            # Elle a le butin : elle vise directement le nid (home_pos)
            target_angle = math.atan2(self.home_pos.y() - self.pos.y(), 
                                      self.home_pos.x() - self.pos.x())
            # On lisse le virage vers le nid
            diff = (target_angle - self.angle + math.pi) % (2 * math.pi) - math.pi
            self.angle += diff * self.sensibility
        elif self.endurance > 0 and pheromones:
            # Elle cherche : elle suit les traces laissées par les autres
            best_angle = self.sense_pheromones(pheromones)
            if best_angle is not None:
                diff = (best_angle - self.angle + math.pi) % (2 * math.pi) - math.pi
                self.angle += diff * self.sensibility

        # Mouvement et bruit aléatoire
        self.angle += random.uniform(-0.15, 0.15)
        dx = math.cos(self.angle) * speed
        dy = math.sin(self.angle) * speed
        
        new_x = self.pos.x() + dx
        new_y = self.pos.y() + dy

        # Collisions
        collision = False
        for wall in walls:
            if math.sqrt((new_x - wall.x())**2 + (new_y - wall.y())**2) < 12:
                collision = True; break
        
        if collision or new_x < 0 or new_x > width or new_y < 0 or new_y > height:
            self.angle += math.pi 
        else:
            self.pos.setX(new_x)
            self.pos.setY(new_y)

    def sense_pheromones(self, pheromones):
        strongest_phero = None
        max_intensity = -1
        for phero in pheromones:
            dist = math.sqrt((self.pos.x() - phero.pos.x())**2 + (self.pos.y() - phero.pos.y())**2)
            if dist < self.vision_range:
                angle_to_phero = math.atan2(phero.pos.y() - self.pos.y(), phero.pos.x() - self.pos.x())
                # Ne regarde que devant elle
                diff = (angle_to_phero - self.angle + math.pi) % (2 * math.pi) - math.pi
                if abs(diff) < math.pi / 3:
                    if phero.intensity > max_intensity:
                        max_intensity = phero.intensity
                        strongest_phero = angle_to_phero
        return strongest_phero

class SimulationCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(800, 600)
        self.ants, self.walls, self.foods, self.nests, self.pheromones = [], [], [], [], []
        self.current_tool = TOOL_WALL
        self.ant_speed = 2.0
        self.evaporation_rate = 0.005

    def set_tool(self, tool): self.current_tool = tool
    def clear_all(self):
        self.ants.clear(); self.walls.clear(); self.foods.clear(); self.nests.clear(); self.pheromones.clear()
        self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.current_tool == TOOL_WALL:
            self.walls.append(QPointF(event.position().x(), event.position().y()))
            self.update()

    def mousePressEvent(self, event):
        p = QPointF(event.position().x(), event.position().y())
        if self.current_tool == TOOL_WALL: self.walls.append(p)
        elif self.current_tool == TOOL_FOOD: self.foods.append(p)
        elif self.current_tool == TOOL_NEST:
            self.nests.append(p)
            for _ in range(30): self.ants.append(Ant(p.x(), p.y()))
        self.update()

    def update_logic(self):
        for ant in self.ants:
            ant.move(self.width(), self.height(), self.walls, self.pheromones, self.ant_speed)
            
            # Dépôt de phéromones uniquement au retour (pour marquer le chemin vers la nourriture)
            if ant.has_food and random.random() < 0.2:
                self.pheromones.append(Pheromone(ant.pos.x(), ant.pos.y()))
            
            # Détection nourriture
            if not ant.has_food and ant.endurance > 0:
                for f in self.foods:
                    if math.sqrt((ant.pos.x()-f.x())**2 + (ant.pos.y()-f.y())**2) < 15:
                        ant.has_food = True
                        ant.angle += math.pi # Demi-tour
            # Retour au nid
            else:
                for n in self.nests:
                    if math.sqrt((ant.pos.x()-n.x())**2 + (ant.pos.y()-n.y())**2) < 20:
                        ant.has_food = False
                        ant.endurance = ant.max_endurance
                        ant.angle += math.pi # Repart explorer

        for phero in self.pheromones[:]:
            phero.evaporate(self.evaporation_rate)
            if phero.intensity <= 0: self.pheromones.remove(phero)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), Qt.GlobalColor.white)

        for phero in self.pheromones:
            color = QColor(100, 100, 255)
            color.setAlphaF(phero.intensity * 0.7)
            painter.setPen(QPen(color, 2))
            painter.drawPoint(phero.pos)

        painter.setBrush(QBrush(QColor(80, 80, 80)))
        for w in self.walls: painter.drawEllipse(w, 10, 10)
        painter.setBrush(QBrush(Qt.GlobalColor.green))
        for f in self.foods: painter.drawEllipse(f, 8, 8)
        painter.setBrush(QBrush(QColor(139, 69, 19)))
        for n in self.nests: painter.drawEllipse(n, 20, 20)

        for ant in self.ants:
            color = Qt.GlobalColor.red if ant.has_food else (Qt.GlobalColor.lightGray if ant.endurance <= 0 else Qt.GlobalColor.black)
            painter.setPen(QPen(color, 4))
            painter.drawPoint(ant.pos)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simulation Fourmilière - Boussole Interne")
        main_widget = QWidget(); self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)

        draw_controls = QHBoxLayout()
        for txt, tool in [("Murs", TOOL_WALL), ("Nourriture", TOOL_FOOD), ("Nid", TOOL_NEST)]:
            b = QPushButton(txt); b.clicked.connect(lambda chk, t=tool: self.canvas.set_tool(t))
            draw_controls.addWidget(b)
        
        sim_controls = QHBoxLayout()
        self.btn_pause = QPushButton("Pause"); self.btn_pause.clicked.connect(self.toggle_pause)
        btn_reset = QPushButton("Reset"); btn_reset.clicked.connect(lambda: self.canvas.clear_all())
        self.slider = QSlider(Qt.Orientation.Horizontal); self.slider.setRange(0, 100); self.slider.setValue(25)
        self.slider.valueChanged.connect(self.update_speed)
        
        sim_controls.addWidget(self.btn_pause); sim_controls.addWidget(btn_reset)
        sim_controls.addWidget(QLabel("Vitesse:")); sim_controls.addWidget(self.slider)
        
        layout.addLayout(draw_controls); layout.addLayout(sim_controls)
        self.canvas = SimulationCanvas(); layout.addWidget(self.canvas)

        self.timer = QTimer(); self.timer.timeout.connect(self.run_loop)
        self.is_paused = False; self.timer.start(30)

    def toggle_pause(self):
        if self.is_paused: self.timer.start(30)
        else: self.timer.stop()
        self.is_paused = not self.is_paused
        self.btn_pause.setText("Reprendre" if self.is_paused else "Pause")

    def update_speed(self, value): self.canvas.ant_speed = value / 10.0
    def run_loop(self): self.canvas.update_logic(); self.canvas.update()

if __name__ == "__main__":
    app = QApplication(sys.argv); window = MainWindow(); window.show(); sys.exit(app.exec())