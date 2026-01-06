import random
import time
import sys
import math
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Any, Union

# Enum untuk tipe sel di dunia
class JenisTile(Enum):
    KOSONG = ' '
    DINDING = '#'
    POHON = '♣'
    AIR = '~'
    BATU = '■'
    PEMAIN = 'P'
    NPC = 'N'
    MONSTER = 'M'
    BOSS = 'B'
    QUEST = 'Q'
    PINTU = 'D'
    PETI = 'C'
    JALAN = '.'
    TOKO = 'S'
    PENYEMBUH = 'H'
    BOM = '💣'
    JEBAKAN = '^'
    JEMBATAN = '='
    LAVA = '🔥'
    PORTAL = 'O'

# Enum untuk arah pergerakan
class Arah(Enum):
    ATAS = (0, -1)
    BAWAH = (0, 1)
    KIRI = (-1, 0)
    KANAN = (1, 0)
    TIDAK = (0, 0)

# Enum untuk tipe item
class JenisItem(Enum):
    SENJATA = 1
    ZIRAH = 2
    RAMUAN = 3
    QUEST = 4
    MATERIAL = 5
    BOM = 6
    KUNCI = 7
    JEBAKAN = 8

# Enum untuk tipe quest
class JenisQuest(Enum):
    BUNUH = 1
    KUMPULKAN = 2
    JELAJAHI = 3
    KAWAL = 4

# Data class untuk item
@dataclass
class Item:
    id: int
    nama: str
    jenis: JenisItem
    nilai: int
    harga: int
    deskripsi: str
    tingkat_jatuh: float = 0.0
    daya_tahan: int = 0

# Data class untuk stats entity
@dataclass
class Stats:
    kesehatan: int
    kesehatan_maks: int
    stamina: int
    stamina_maks: int
    serangan: int
    pertahanan: int
    tingkat: int = 1
    exp: int = 0
    mana: int = 0
    mana_maks: int = 0
    serangan_sihir: int = 0

# Data class untuk koordinat
@dataclass
class Posisi:
    x: int
    y: int
    
    def __add__(self, other):
        if isinstance(other, Posisi):
            return Posisi(self.x + other.x, self.y + other.y)
        elif isinstance(other, tuple) and len(other) == 2:
            return Posisi(self.x + other[0], self.y + other[1])
        return NotImplemented
    
    def __eq__(self, other):
        if isinstance(other, Posisi):
            return self.x == other.x and self.y == other.y
        return False
    
    def ke_tuple(self):
        return (self.x, self.y)

# Kelas untuk Bomb
class Bom:
    def __init__(self, kerusakan: int, radius: int, waktu: int):
        self.kerusakan = kerusakan
        self.radius = radius
        self.waktu = waktu
        self.posisi = Posisi(0, 0)
    
    def tempatkan(self, posisi: Posisi):
        self.posisi = posisi
        return self
    
    def meledak(self):
        area_terpengaruh = []
        for dy in range(-self.radius, self.radius + 1):
            for dx in range(-self.radius, self.radius + 1):
                if dx*dx + dy*dy <= self.radius*self.radius:
                    area_terpengaruh.append(Posisi(self.posisi.x + dx, self.posisi.y + dy))
        return area_terpengaruh

# Kelas untuk Trap
class Jebakan:
    def __init__(self, kerusakan: int, terlihat: bool = False):
        self.kerusakan = kerusakan
        self.terlihat = terlihat
        self.posisi = Posisi(0, 0)
    
    def tempatkan(self, posisi: Posisi):
        self.posisi = posisi
        return self
    
    def picu(self):
        return self.kerusakan

# Kelas untuk NPC
class NPC:
    def __init__(self, nama: str, dialog: str, bermusuhan: bool = False, quest: Optional[Any] = None, 
                 stats: Optional[Stats] = None, tipe_pergerakan: str = "diam", rute_patroli: Optional[List[Posisi]] = None):
        self.nama = nama
        self.dialog = dialog
        self.bermusuhan = bermusuhan
        self.quest = quest
        self.stats = stats or Stats(100, 100, 50, 50, 15, 5)
        self.inventaris = {}
        self.tipe_pergerakan = tipe_pergerakan
        self.rute_patroli = rute_patroli or []
        self.indeks_patroli = 0
        self.posisi = Posisi(0, 0)
    
    def bicara(self):
        if self.quest is not None and not self.quest.selesai:
            return f"{self.nama}: {self.dialog}\nQuest: {self.quest.deskripsi}"
        return f"{self.nama}: {self.dialog}"
    
    def serang_pemain(self):
        kerusakan = random.randint(self.stats.serangan - 5, self.stats.serangan + 5)
        return kerusakan
    
    def bergerak(self, dunia):
        if self.tipe_pergerakan == "diam":
            return False
        
        elif self.tipe_pergerakan == "patroli" and self.rute_patroli:
            if not self.rute_patroli:
                return False
                
            pos_berikutnya = self.rute_patroli[self.indeks_patroli]
            dx = 1 if pos_berikutnya.x > self.posisi.x else -1 if pos_berikutnya.x < self.posisi.x else 0
            dy = 1 if pos_berikutnya.y > self.posisi.y else -1 if pos_berikutnya.y < self.posisi.y else 0
            
            x_baru, y_baru = self.posisi.x + dx, self.posisi.y + dy
            
            if dunia.bisa_dilewati(x_baru, y_baru):
                dunia.hapus_entity(self.posisi.x, self.posisi.y)
                self.posisi = Posisi(x_baru, y_baru)
                dunia.tambah_entity(x_baru, y_baru, self, "npc")
            
            if self.posisi == pos_berikutnya:
                self.indeks_patroli = (self.indeks_patroli + 1) % len(self.rute_patroli)
            
            return True
        
        elif self.tipe_pergerakan == "acak":
            arah_list = [a for a in Arah if a != Arah.TIDAK]
            random.shuffle(arah_list)
            
            for arah in arah_list:
                dx, dy = arah.value
                x_baru, y_baru = self.posisi.x + dx, self.posisi.y + dy
                
                if dunia.bisa_dilewati(x_baru, y_baru):
                    dunia.hapus_entity(self.posisi.x, self.posisi.y)
                    self.posisi = Posisi(x_baru, y_baru)
                    dunia.tambah_entity(x_baru, y_baru, self, "npc")
                    return True
            
            return False
        return False

# Kelas untuk Monster
class Monster:
    def __init__(self, nama: str, stats: Stats, item_jatuh: Optional[Dict[int, float]] = None, 
                 tipe_pergerakan: str = "acak", jangkauan_aggro: int = 5):
        self.nama = nama
        self.stats = stats
        self.item_jatuh = item_jatuh or {}
        self.tipe_pergerakan = tipe_pergerakan
        self.jangkauan_aggro = jangkauan_aggro
        self.posisi = Posisi(0, 0)
        self.target = None
    
    def terima_kerusakan(self, kerusakan: int):
        kerusakan_nyata = max(1, kerusakan - self.stats.pertahanan)
        self.stats.kesehatan -= kerusakan_nyata
        return kerusakan_nyata
    
    def serang_pemain(self):
        return random.randint(self.stats.serangan - 5, self.stats.serangan + 5)
    
    def jatuhkan_item(self):
        item_terjatuh = {}
        for item_id, tingkat_jatuh in self.item_jatuh.items():
            if random.random() < tingkat_jatuh:
                item_terjatuh[item_id] = item_terjatuh.get(item_id, 0) + 1
        return item_terjatuh
    
    def bergerak(self, dunia, posisi_pemain: Tuple[int, int]):
        x_pemain, y_pemain = posisi_pemain
        jarak = math.sqrt((self.posisi.x - x_pemain)**2 + (self.posisi.y - y_pemain)**2)
        
        if jarak <= self.jangkauan_aggro:
            dx = 1 if x_pemain > self.posisi.x else -1 if x_pemain < self.posisi.x else 0
            dy = 1 if y_pemain > self.posisi.y else -1 if y_pemain < self.posisi.y else 0
            
            if random.random() < 0.3:
                dx = random.choice([-1, 0, 1])
                dy = random.choice([-1, 0, 1])
            
            x_baru, y_baru = self.posisi.x + dx, self.posisi.y + dy
            
            if dunia.bisa_dilewati(x_baru, y_baru):
                dunia.hapus_entity(self.posisi.x, self.posisi.y)
                self.posisi = Posisi(x_baru, y_baru)
                dunia.tambah_entity(x_baru, y_baru, self, "monster")
                return True
        
        elif self.tipe_pergerakan == "acak":
            arah_list = [a for a in Arah if a != Arah.TIDAK]
            random.shuffle(arah_list)
            
            for arah in arah_list:
                dx, dy = arah.value
                x_baru, y_baru = self.posisi.x + dx, self.posisi.y + dy
                
                if dunia.bisa_dilewati(x_baru, y_baru):
                    dunia.hapus_entity(self.posisi.x, self.posisi.y)
                    self.posisi = Posisi(x_baru, y_baru)
                    dunia.tambah_entity(x_baru, y_baru, self, "monster")
                    return True
        
        return False

# Kelas untuk Boss
class Boss(Monster):
    def __init__(self, nama: str, stats: Stats, item_jatuh: Optional[Dict[int, float]] = None, 
                 serangan_khusus: Optional[callable] = None, tipe_pergerakan: str = "acak", jangkauan_aggro: int = 7):
        super().__init__(nama, stats, item_jatuh, tipe_pergerakan, jangkauan_aggro)
        self.serangan_khusus = serangan_khusus or self.serangan_khusus_default
        self.cooldown_serangan_khusus = 0
    
    def serangan_khusus_default(self):
        return self.stats.serangan * 2
    
    def gunakan_serangan_khusus(self):
        if self.cooldown_serangan_khusus <= 0:
            self.cooldown_serangan_khusus = 3
            return self.serangan_khusus()
        return 0
    
    def bergerak(self, dunia, posisi_pemain: Tuple[int, int]):
        hasil = super().bergerak(dunia, posisi_pemain)
        if self.cooldown_serangan_khusus > 0:
            self.cooldown_serangan_khusus -= 1
        return hasil

# Kelas untuk Quest
class Quest:
    def __init__(self, nama: str, deskripsi: str, jenis_quest: JenisQuest, target: str, 
                 jumlah_target: int, item_hadiah: Dict[int, int], exp_hadiah: int, emas_hadiah: int = 0):
        self.nama = nama
        self.deskripsi = deskripsi
        self.jenis_quest = jenis_quest
        self.target = target
        self.jumlah_target = jumlah_target
        self.jumlah_sekarang = 0
        self.selesai = False
        self.item_hadiah = item_hadiah
        self.exp_hadiah = exp_hadiah
        self.emas_hadiah = emas_hadiah
    
    def perbarui_progres(self, jenis: str, jumlah: int = 1):
        if jenis == self.target and not self.selesai:
            self.jumlah_sekarang += jumlah
            if self.jumlah_sekarang >= self.jumlah_target:
                self.selesai = True
                return True
        return False

# Kelas untuk Player
class Pemain:
    def __init__(self, nama: str):
        self.nama = nama
        self.stats = Stats(100, 100, 100, 100, 20, 10, 1, 0, 50, 50, 15)
        self.inventaris: Dict[int, Tuple[Item, int]] = {}
        self.diperlengkapi = {"senjata": None, "zirah": None, "aksesori": None}
        self.quests: List[Quest] = []
        self.posisi = Posisi(0, 0)
        self.dunia_sekarang = "dunia_utama"
        self.emas = 100
        self.jumlah_bunuh: Dict[str, int] = {}
        self.area_ditemukan = set()
        self.skill = {"serangan_ganda": False, "bola_api": False, "sembuh": False, "teleportasi": False}
        self.tingkat_skill = {"serangan_ganda": 0, "bola_api": 0, "sembuh": 0, "teleportasi": 0}
    
    def terima_kerusakan(self, kerusakan: int):
        pertahanan = self.stats.pertahanan
        if self.diperlengkapi["zirah"]:
            pertahanan += self.diperlengkapi["zirah"].nilai
        
        kerusakan_nyata = max(1, kerusakan - pertahanan)
        self.stats.kesehatan -= kerusakan_nyata
        return kerusakan_nyata
    
    def serang_monster(self, adalah_serangan_ganda: bool = False):
        # Menggunakan stamina hanya saat menyerang dalam pertempuran
        if not self.gunakan_stamina(10):
            print("Stamina tidak cukup untuk menyerang!")
            return 0
            
        serangan_dasar = self.stats.serangan
        if self.diperlengkapi["senjata"]:
            serangan_dasar += self.diperlengkapi["senjata"].nilai
        
        kerusakan = random.randint(serangan_dasar - 5, serangan_dasar + 5)
        
        if adalah_serangan_ganda and self.skill["serangan_ganda"] and random.random() < 0.3 + 0.1 * self.tingkat_skill["serangan_ganda"]:
            kerusakan *= 2
            print("Serangan ganda!")
        
        return kerusakan
    
    def gunakan_sihir(self, nama_sihir: str):
        if nama_sihir == "bola_api" and self.skill["bola_api"]:
            if self.stats.mana >= 20:
                self.stats.mana -= 20
                kerusakan = self.stats.serangan_sihir + 10 * self.tingkat_skill["bola_api"]
                print(f"Bola api! Mengakibatkan {kerusakan} kerusakan sihir.")
                return kerusakan
            else:
                print("Mana tidak cukup!")
                return 0
        
        elif nama_sihir == "sembuh" and self.skill["sembuh"]:
            if self.stats.mana >= 15:
                self.stats.mana -= 15
                jumlah_sembuh = 30 + 10 * self.tingkat_skill["sembuh"]
                self.stats.kesehatan = min(self.stats.kesehatan_maks, self.stats.kesehatan + jumlah_sembuh)
                print(f"Disembuhkan {jumlah_sembuh} HP.")
                return -jumlah_sembuh
            else:
                print("Mana tidak cukup!")
                return 0
        
        elif nama_sihir == "teleportasi" and self.skill["teleportasi"]:
            if self.stats.mana >= 30:
                self.stats.mana -= 30
                print("Anda menggunakan teleportasi!")
                return 999
            else:
                print("Mana tidak cukup!")
                return 0
        
        print("Sihir tidak dikenal atau belum dipelajari!")
        return 0
    
    def gunakan_stamina(self, jumlah: int):
        if self.stats.stamina >= jumlah:
            self.stats.stamina -= jumlah
            return True
        return False
    
    def pulihkan_stamina(self, jumlah: int):
        self.stats.stamina = min(self.stats.stamina_maks, self.stats.stamina + jumlah)
    
    def pulihkan_mana(self, jumlah: int):
        self.stats.mana = min(self.stats.mana_maks, self.stats.mana + jumlah)
    
    def tambah_exp(self, jumlah: int):
        self.stats.exp += jumlah
        if self.stats.exp >= self.dapatkan_exp_untuk_naik_level():
            self.naik_level()
    
    def dapatkan_exp_untuk_naik_level(self):
        return 100 * (2 ** (self.stats.tingkat - 1))
    
    def naik_level(self):
        self.stats.tingkat += 1
        self.stats.exp = 0
        self.stats.kesehatan_maks += 20
        self.stats.kesehatan = self.stats.kesehatan_maks
        self.stats.stamina_maks += 10
        self.stats.stamina = self.stats.stamina_maks
        self.stats.mana_maks += 5
        self.stats.mana = self.stats.mana_maks
        self.stats.serangan += 5
        self.stats.pertahanan += 3
        self.stats.serangan_sihir += 2
        
        if not any(self.skill.values()) or random.random() < 0.5:
            skill_terpilih = random.choice(list(self.skill.keys()))
            if not self.skill[skill_terpilih]:
                self.skill[skill_terpilih] = True
                print(f"Mempelajari skill baru: {skill_terpilih.replace('_', ' ').title()}!")
            else:
                self.tingkat_skill[skill_terpilih] += 1
                print(f"Meningkatkan skill: {skill_terpilih.replace('_', ' ').title()} ke level {self.tingkat_skill[skill_terpilih]}!")
        
        print(f"Naik level! Anda sekarang level {self.stats.tingkat}!")
    
    def tambah_item(self, item: Item, kuantitas: int = 1):
        if item.id in self.inventaris:
            item_sekarang, kuantitas_sekarang = self.inventaris[item.id]
            self.inventaris[item.id] = (item_sekarang, kuantitas_sekarang + kuantitas)
        else:
            self.inventaris[item.id] = (item, kuantitas)
    
    def hapus_item(self, item_id: int, kuantitas: int = 1):
        if item_id in self.inventaris:
            item, kuantitas_sekarang = self.inventaris[item_id]
            if kuantitas_sekarang <= kuantitas:
                del self.inventaris[item_id]
                return item, kuantitas_sekarang
            else:
                self.inventaris[item_id] = (item, kuantitas_sekarang - kuantitas)
                return item, kuantitas
        return None, 0
    
    def gunakan_item(self, item_id: int):
        if item_id in self.inventaris:
            item, kuantitas = self.inventaris[item_id]
            if item.jenis == JenisItem.RAMUAN:
                if item.nama == "Ramuan Kesehatan":
                    self.stats.kesehatan = min(self.stats.kesehatan_maks, self.stats.kesehatan + item.nilai)
                    print(f"Memakai Ramuan Kesehatan. Memulihkan {item.nilai} HP.")
                elif item.nama == "Ramuan Stamina":
                    self.stats.stamina = min(self.stats.stamina_maks, self.stats.stamina + item.nilai)
                    print(f"Memakai Ramuan Stamina. Memulihkan {item.nilai} Stamina.")
                elif item.nama == "Ramuan Mana":
                    self.stats.mana = min(self.stats.mana_maks, self.stats.mana + item.nilai)
                    print(f"Memakai Ramuan Mana. Memulihkan {item.nilai} Mana.")
                
                self.hapus_item(item_id, 1)
                return True
            
            elif item.jenis == JenisItem.BOM:
                print("Tempatkan bom dengan perintah 'tempatkan bom'")
                return False
                
            elif item.jenis == JenisItem.JEBAKAN:
                print("Tempatkan jebakan dengan perintah 'tempatkan jebakan'")
                return False
        return False
    
    def perlengkapi_item(self, item_id: int):
        if item_id in self.inventaris:
            item, kuantitas = self.inventaris[item_id]
            if item.jenis == JenisItem.SENJATA:
                if self.diperlengkapi["senjata"]:
                    self.tambah_item(self.diperlengkapi["senjata"])
                self.diperlengkapi["senjata"] = item
                self.hapus_item(item_id, 1)
                print(f"Memperlengkapi {item.nama}.")
                return True
            elif item.jenis == JenisItem.ZIRAH:
                if self.diperlengkapi["zirah"]:
                    self.tambah_item(self.diperlengkapi["zirah"])
                self.diperlengkapi["zirah"] = item
                self.hapus_item(item_id, 1)
                print(f"Memperlengkapi {item.nama}.")
                return True
            elif item.jenis == JenisItem.QUEST and item.nama == "Jimat Ajaib":
                if self.diperlengkapi["aksesori"]:
                    self.tambah_item(self.diperlengkapi["aksesori"])
                self.diperlengkapi["aksesori"] = item
                self.hapus_item(item_id, 1)
                print(f"Memperlengkapi {item.nama}.")
                return True
        return False
    
    def lepas_item(self, slot: str):
        if slot in self.diperlengkapi and self.diperlengkapi[slot]:
            item = self.diperlengkapi[slot]
            self.tambah_item(item)
            self.diperlengkapi[slot] = None
            print(f"Melepas {item.nama} dari {slot}.")
            return True
        return False
    
    def tambah_quest(self, quest: Quest):
        self.quests.append(quest)
    
    def perbarui_quests(self, jenis_quest: JenisQuest, target: str, jumlah: int = 1):
        quests_selesai = []
        for quest in self.quests:
            if quest.jenis_quest == jenis_quest and quest.target == target and not quest.selesai:
                if quest.perbarui_progres(target, jumlah):
                    quests_selesai.append(quest)
        
        for quest in quests_selesai:
            print(f"Quest selesai: {quest.nama}")
            print(f"Hadiah: {quest.exp_hadiah} EXP, {quest.emas_hadiah} Emas")
            self.tambah_exp(quest.exp_hadiah)
            self.emas += quest.emas_hadiah
            for item_id, kuantitas in quest.item_hadiah.items():
                item = DATABASE_ITEM[item_id]
                self.tambah_item(item, kuantitas)
                print(f"Menerima {item.nama} x{kuantitas}")
        
        return len(quests_selesai) > 0
    
    def tempatkan_bom(self, item_id: int, dunia):
        if item_id in self.inventaris:
            item, kuantitas = self.inventaris[item_id]
            if item.jenis == JenisItem.BOM:
                bom = Bom(item.nilai, 2, 3)
                bom.posisi = self.posisi
                dunia.tambah_entity(self.posisi.x, self.posisi.y, bom, "bomb")
                self.hapus_item(item_id, 1)
                print(f"Menempatkan bom di posisi Anda. Akan meledak dalam 3 giliran!")
                return True
        return False
    
    def tempatkan_jebakan(self, item_id: int, dunia):
        if item_id in self.inventaris:
            item, kuantitas = self.inventaris[item_id]
            if item.jenis == JenisItem.JEBAKAN:
                jebakan = Jebakan(item.nilai, False)
                jebakan.posisi = self.posisi
                dunia.tambah_entity(self.posisi.x, self.posisi.y, jebakan, "trap")
                self.hapus_item(item_id, 1)
                print(f"Menempatkan jebakan tersembunyi di posisi Anda!")
                return True
        return False

# Database item
DATABASE_ITEM = {
    1: Item(1, "Pedang Besi", JenisItem.SENJATA, 10, 50, "Pedang besi dasar", 0.2),
    2: Item(2, "Pedang Baja", JenisItem.SENJATA, 15, 100, "Pedang baja yang lebih kuat", 0.1),
    3: Item(3, "Pembunuh Naga", JenisItem.SENJATA, 25, 500, "Pedang kuat yang dapat membunuh naga", 0.01),
    4: Item(4, "Zirah Kulit", JenisItem.ZIRAH, 5, 40, "Zirah kulit dasar", 0.15),
    5: Item(5, "Baju Zirah", JenisItem.ZIRAH, 10, 120, "Zirah rantai yang kuat", 0.08),
    6: Item(6, "Zirah Sisik Naga", JenisItem.ZIRAH, 20, 400, "Zirah terbuat dari sisik naga", 0.02),
    7: Item(7, "Ramuan Kesehatan", JenisItem.RAMUAN, 30, 20, "Memulihkan 30 HP", 0.3),
    8: Item(8, "Ramuan Stamina", JenisItem.RAMUAN, 40, 15, "Memulihkan 40 Stamina", 0.25),
    9: Item(9, "Ramuan Mana", JenisItem.RAMUAN, 30, 25, "Memulihkan 30 Mana", 0.2),
    10: Item(10, "Ramuan Kesehatan Besar", JenisItem.RAMUAN, 60, 40, "Memulihkan 60 HP", 0.1),
    11: Item(11, "Taring Naga", JenisItem.QUEST, 0, 100, "Taring dari naga perkasa", 0.05),
    12: Item(12, "Telinga Goblin", JenisItem.QUEST, 0, 5, "Bukti kekalahan goblin", 0.4),
    13: Item(13, "Kulit Serigala", JenisItem.QUEST, 0, 10, "Kulit dari serigala", 0.3),
    14: Item(14, "Kunci Kuno", JenisItem.KUNCI, 0, 1, "Kunci kuno untuk membuka misteri", 0.01),
    15: Item(15, "Bijih Mithril", JenisItem.MATERIAL, 0, 30, "Bijih langka untuk kerajinan", 0.15),
    16: Item(16, "Bulu Phoenix", JenisItem.MATERIAL, 0, 80, "Bulu dari phoenix mitos", 0.03),
    17: Item(17, "Jimat Ajaib", JenisItem.QUEST, 5, 200, "Meningkatkan kekuatan sihir", 0.01),
    18: Item(18, "Bom Kecil", JenisItem.BOM, 30, 35, "Meledak setelah 3 giliran", 0.1, 1),
    19: Item(19, "Bom Besar", JenisItem.BOM, 60, 70, "Ledakan besar setelah 3 giliran", 0.05, 1),
    20: Item(20, "Jebakan Beruang", JenisItem.JEBAKAN, 20, 30, "Mengakibatkan kerusakan saat diinjak", 0.15, 1),
}

# Kelas untuk Dunia
class Dunia:
    def __init__(self, nama: str, lebar: int, tinggi: int):
        self.nama = nama
        self.lebar = lebar
        self.tinggi = tinggi
        self.grid = [[JenisTile.KOSONG for _ in range(lebar)] for _ in range(tinggi)]
        self.entities: Dict[Tuple[int, int], Tuple[Any, str]] = {}
        self.quests: Dict[str, Quest] = {}
        self.bombs: List[Bom] = []
        self.traps: List[Jebakan] = []
    
    def generate_medan(self, tipe_dunia: str):
        for y in range(self.tinggi):
            for x in range(self.lebar):
                if tipe_dunia == "dunia_utama":
                    if random.random() < 0.05:
                        self.grid[y][x] = JenisTile.BATU
                    elif random.random() < 0.07:
                        self.grid[y][x] = JenisTile.POHON
                    elif random.random() < 0.03:
                        self.grid[y][x] = JenisTile.AIR
                    elif random.random() < 0.01:
                        self.grid[y][x] = JenisTile.LAVA
                elif tipe_dunia == "dunia_bawah":
                    if random.random() < 0.1:
                        self.grid[y][x] = JenisTile.BATU
                    elif random.random() < 0.08:
                        self.grid[y][x] = JenisTile.DINDING
                    elif random.random() < 0.02:
                        self.grid[y][x] = JenisTile.AIR
                    elif random.random() < 0.04:
                        self.grid[y][x] = JenisTile.LAVA
                elif tipe_dunia == "dunia_awan":
                    if random.random() < 0.06:
                        self.grid[y][x] = JenisTile.BATU
                    elif random.random() < 0.04:
                        self.grid[y][x] = JenisTile.PETI
                    elif random.random() < 0.02:
                        self.grid[y][x] = JenisTile.PORTAL
                elif tipe_dunia == "hutan":
                    if random.random() < 0.15:
                        self.grid[y][x] = JenisTile.POHON
                    elif random.random() < 0.05:
                        self.grid[y][x] = JenisTile.AIR
                    elif random.random() < 0.03:
                        self.grid[y][x] = JenisTile.BATU
                    elif random.random() < 0.01:
                        self.grid[y][x] = JenisTile.JEBAKAN
        
        for _ in range(5):
            x, y = random.randint(0, self.lebar-1), random.randint(0, self.tinggi-1)
            for _ in range(50):
                dx, dy = random.choice(list(Arah)).value
                x_baru, y_baru = x + dx, y + dy
                if 0 <= x_baru < self.lebar and 0 <= y_baru < self.tinggi:
                    if self.grid[y_baru][x_baru] == JenisTile.KOSONG:
                        self.grid[y_baru][x_baru] = JenisTile.JALAN
                    x, y = x_baru, y_baru
        
        for y in range(1, self.tinggi-1):
            for x in range(1, self.lebar-1):
                if (self.grid[y][x] == JenisTile.AIR and 
                    (self.grid[y-1][x] == JenisTile.JALAN or self.grid[y+1][x] == JenisTile.JALAN or
                     self.grid[y][x-1] == JenisTile.JALAN or self.grid[y][x+1] == JenisTile.JALAN)):
                    if random.random() < 0.3:
                        self.grid[y][x] = JenisTile.JEMBATAN
    
    def tambah_entity(self, x: int, y: int, entity: Any, tipe_entity: str):
        if 0 <= x < self.lebar and 0 <= y < self.tinggi:
            if (x, y) not in self.entities:
                self.entities[(x, y)] = (entity, tipe_entity)
                
                if hasattr(entity, 'posisi'):
                    entity.posisi = Posisi(x, y)
                    
                return True
        return False
    
    def hapus_entity(self, x: int, y: int):
        if (x, y) in self.entities:
            del self.entities[(x, y)]
            return True
        return False
    
    def dapatkan_entity(self, x: int, y: int):
        return self.entities.get((x, y), (None, None))
    
    def bisa_dilewati(self, x: int, y: int):
        if not (0 <= x < self.lebar and 0 <= y < self.tinggi):
            return False
        
        tile = self.grid[y][x]
        if tile in [JenisTile.DINDING, JenisTile.AIR, JenisTile.LAVA, JenisTile.BATU, JenisTile.POHON]:
            return False
        
        if (x, y) in self.entities:
            entity, tipe = self.entities[(x, y)]
            if tipe in ["monster", "npc", "boss"]:
                return False
        
        return True
    
    def dapatkan_tile(self, x: int, y: int):
        if 0 <= x < self.lebar and 0 <= y < self.tinggi:
            return self.grid[y][x]
        return JenisTile.DINDING
    
    def update_bombs(self):
        bom_terpengaruh = []
        for pos, (entity, tipe) in list(self.entities.items()):
            if tipe == "bomb":
                bom = entity
                bom.waktu -= 1
                if bom.waktu <= 0:
                    bom_terpengaruh.extend(bom.meledak())
                    self.hapus_entity(pos[0], pos[1])
        
        for pos in bom_terpengaruh:
            x, y = pos.x, pos.y
            entity, tipe = self.dapatkan_entity(x, y)
            if entity:
                if tipe == "monster" or tipe == "boss":
                    entity.terima_kerusakan(bom.kerusakan)
                    print(f"Bom meledak! {entity.nama} menerima {bom.kerusakan} kerusakan!")
                elif tipe == "player":
                    entity.terima_kerusakan(bom.kerusakan // 2)
                    print(f"Bom meledak! Anda menerima {bom.kerusakan // 2} kerusakan!")
    
    def update_traps(self, pemain):
        for pos, (entity, tipe) in list(self.entities.items()):
            if tipe == "trap" and entity.posisi == pemain.posisi:
                kerusakan = entity.picu()
                pemain.terima_kerusakan(kerusakan)
                print(f"Anda menginjak jebakan! Menerima {kerusakan} kerusakan!")
                self.hapus_entity(pos[0], pos[1])
    
    def render(self, pemain, jangkauan_visibilitas: int = 10):
        x_pemain, y_pemain = pemain.posisi.x, pemain.posisi.y
        
        # Tambahkan area yang ditemukan
        for dy in range(-jangkauan_visibilitas, jangkauan_visibilitas + 1):
            for dx in range(-jangkauan_visibilitas, jangkauan_visibilitas + 1):
                if 0 <= x_pemain + dx < self.lebar and 0 <= y_pemain + dy < self.tinggi:
                    pemain.area_ditemukan.add((x_pemain + dx, y_pemain + dy))
        
        # Render area yang sudah ditemukan
        for y in range(max(0, y_pemain - jangkauan_visibilitas), min(self.tinggi, y_pemain + jangkauan_visibilitas + 1)):
            baris = []
            for x in range(max(0, x_pemain - jangkauan_visibilitas), min(self.lebar, x_pemain + jangkauan_visibilitas + 1)):
                if (x, y) in pemain.area_ditemukan:
                    if (x, y) == (x_pemain, y_pemain):
                        baris.append(JenisTile.PEMAIN.value)
                    elif (x, y) in self.entities:
                        entity, tipe = self.entities[(x, y)]
                        if tipe == "monster":
                            baris.append(JenisTile.MONSTER.value)
                        elif tipe == "npc":
                            baris.append(JenisTile.NPC.value)
                        elif tipe == "boss":
                            baris.append(JenisTile.BOSS.value)
                        elif tipe == "quest":
                            baris.append(JenisTile.QUEST.value)
                        elif tipe == "bomb":
                            baris.append(JenisTile.BOM.value)
                        elif tipe == "trap":
                            baris.append(JenisTile.JEBAKAN.value)
                        else:
                            baris.append(self.grid[y][x].value)
                    else:
                        baris.append(self.grid[y][x].value)
                else:
                    baris.append('?')
            print(''.join(baris))
        
        # Tampilkan status pemain
        print(f"HP: {pemain.stats.kesehatan}/{pemain.stats.kesehatan_maks} | "
              f"Stamina: {pemain.stats.stamina}/{pemain.stats.stamina_maks} | "
              f"Mana: {pemain.stats.mana}/{pemain.stats.mana_maks} | "
              f"Level: {pemain.stats.tingkat} | EXP: {pemain.stats.exp}/{pemain.dapatkan_exp_untuk_naik_level()} | "
              f"Emas: {pemain.emas}")

# Fungsi untuk memulai permainan
def mulai_permainan():
    print("Selamat datang di Petualangan Epik!")
    nama = input("Masukkan nama petualang Anda: ")
    pemain = Pemain(nama)
    
    # Inisialisasi dunia
    dunia_utama = Dunia("Dunia Utama", 50, 50)
    dunia_utama.generate_medan("dunia_utama")
    
    # Tambahkan beberapa monster
    for _ in range(15):
        x, y = random.randint(0, 49), random.randint(0, 49)
        if dunia_utama.bisa_dilewati(x, y):
            monster = Monster("Goblin", Stats(30, 30, 20, 20, 8, 2, 1), {12: 0.7, 7: 0.3})
            dunia_utama.tambah_entity(x, y, monster, "monster")
    
    # Tambahkan boss
    boss = Boss("Naga Api", Stats(200, 200, 100, 100, 25, 10, 5), {3: 0.8, 6: 0.5, 11: 1.0})
    dunia_utama.tambah_entity(45, 45, boss, "boss")
    
    # Tambahkan NPC
    npc = NPC("Penjaga Tua", "Hati-hati dengan naga di sudut tenggara!", False, 
              Quest("Kalahkan Naga", "Kalahkan naga yang mengancam desa", JenisQuest.BUNUH, "Naga Api", 1, 
                    {3: 1, 6: 1}, 500, 200))
    dunia_utama.tambah_entity(10, 10, npc, "npc")
    
    # Tempatkan pemain
    pemain.posisi = Posisi(5, 5)
    dunia_utama.tambah_entity(5, 5, pemain, "player")
    
    # Tambahkan quest ke pemain
    quest_goblin = Quest("Bunuh Goblin", "Kumpulkan 5 telinga goblin", JenisQuest.KUMPULKAN, "Goblin", 5, 
                         {4: 1, 7: 3}, 100, 50)
    pemain.tambah_quest(quest_goblin)
    
    print(f"Selamat datang, {pemain.nama}! Anda telah memasuki dunia petualangan.")
    print("Ketik 'bantuan' untuk melihat daftar perintah.")
    
    return pemain, dunia_utama

# Fungsi untuk menampilkan bantuan
def tampilkan_bantuan():
    print("\n=== DAFTAR PERINTAH ===")
    print("gerak [atas/bawah/kiri/kanan] - Bergerak ke arah tertentu")
    print("serang - Menyerang monster di dekat Anda")
    print("sihir [nama_sihir] - Menggunakan sihir (bola_api/sembuh/teleportasi)")
    print("pakai [id_item] - Menggunakan item dari inventaris")
    print("perlengkapi [id_item] - Memperlengkapi senjata atau zirah")
    print("lepas [senjata/zirah/aksesori] - Melepas item yang diperlengkapi")
    print("inventaris - Melihat inventaris")
    print("quest - Melihat daftar quest")
    print("bicara - Berbicara dengan NPC di dekat Anda")
    print("tempatkan bom [id_item] - Menempatkan bom")
    print("tempatkan jebakan [id_item] - Menempatkan jebakan")
    print("status - Melihat status pemain")
    print("simpan - Menyimpan permainan")
    print("muat - Memuat permainan")
    print("keluar - Keluar dari permainan")
    print("bantuan - Menampilkan bantuan ini")

# Fungsi utama permainan
def main():
    pemain, dunia = mulai_permainan()
    
    while True:
        # Render dunia
        dunia.render(pemain)
        
        # Update bom dan jebakan
        dunia.update_bombs()
        dunia.update_traps(pemain)
        
        # Pulihkan stamina secara bertahap (hanya di luar pertempuran)
        pemain.pulihkan_stamina(5)
        pemain.pulihkan_mana(2)
        
        # Input perintah
        perintah = input("\nApa yang ingin Anda lakukan? ").strip().lower().split()
        
        if not perintah:
            continue
        
        if perintah[0] == "gerak" and len(perintah) > 1:
            arah_str = perintah[1]
            arah_map = {
                "atas": Arah.ATAS,
                "bawah": Arah.BAWAH,
                "kiri": Arah.KIRI,
                "kanan": Arah.KANAN
            }
            
            if arah_str in arah_map:
                arah = arah_map[arah_str]
                dx, dy = arah.value
                x_baru, y_baru = pemain.posisi.x + dx, pemain.posisi.y + dy
                
                if dunia.bisa_dilewati(x_baru, y_baru):
                    # Hapus stamina hanya jika ada monster di sekitar
                    monster_di_sekitar = False
                    for dx2 in range(-1, 2):
                        for dy2 in range(-1, 2):
                            entity, tipe = dunia.dapatkan_entity(x_baru + dx2, y_baru + dy2)
                            if tipe in ["monster", "boss"]:
                                monster_di_sekitar = True
                                break
                    
                    # Jika ada monster di sekitar, gunakan stamina untuk bergerak
                    if monster_di_sekitar:
                        if not pemain.gunakan_stamina(5):
                            print("Stamina tidak cukup untuk bergerak di dekat monster!")
                            continue
                    
                    dunia.hapus_entity(pemain.posisi.x, pemain.posisi.y)
                    pemain.posisi = Posisi(x_baru, y_baru)
                    dunia.tambah_entity(x_baru, y_baru, pemain, "player")
                    
                    # Periksa apakah ada quest jelajahi yang perlu diperbarui
                    pemain.perbarui_quests(JenisQuest.JELAJAHI, f"{x_baru},{y_baru}")
                    
                    print(f"Bergerak ke {arah_str}.")
                else:
                    print("Tidak bisa bergerak ke sana.")
            else:
                print("Arah tidak valid. Gunakan: atas, bawah, kiri, kanan")
        
        elif perintah[0] == "serang":
            # Cari monster di sekitar
            monster_ditemukan = False
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    if dx == 0 and dy == 0:
                        continue
                    
                    x_target, y_target = pemain.posisi.x + dx, pemain.posisi.y + dy
                    entity, tipe = dunia.dapatkan_entity(x_target, y_target)
                    
                    if tipe in ["monster", "boss"]:
                        monster_ditemukan = True
                        kerusakan = pemain.serang_monster()
                        
                        if kerusakan > 0:
                            kerusakan_nyata = entity.terima_kerusakan(kerusakan)
                            print(f"Menyerang {entity.nama} dan mengakibatkan {kerusakan_nyata} kerusakan!")
                            
                            if entity.stats.kesehatan <= 0:
                                print(f"{entity.nama} dikalahkan!")
                                item_terjatuh = entity.jatuhkan_item()
                                
                                for item_id, kuantitas in item_terjatuh.items():
                                    item = DATABASE_ITEM[item_id]
                                    pemain.tambah_item(item, kuantitas)
                                    print(f"Mendapatkan {item.nama} x{kuantitas}")
                                
                                # Perbarui quest
                                pemain.perbarui_quests(JenisQuest.BUNUH, entity.nama)
                                
                                # Catat jumlah bunuh
                                pemain.jumlah_bunuh[entity.nama] = pemain.jumlah_bunuh.get(entity.nama, 0) + 1
                                
                                # Beri EXP
                                exp_didapat = entity.stats.tingkat * 20
                                pemain.tambah_exp(exp_didapat)
                                print(f"Mendapatkan {exp_didapat} EXP!")
                                
                                dunia.hapus_entity(x_target, y_target)
            
            if not monster_ditemukan:
                print("Tidak ada monster di sekitar untuk diserang.")
        
        elif perintah[0] == "sihir" and len(perintah) > 1:
            nama_sihir = perintah[1]
            hasil = pemain.gunakan_sihir(nama_sihir)
            
            if hasil > 0:
                if nama_sihir == "teleportasi":
                    # Cari posisi acak yang bisa dilewati
                    for _ in range(20):
                        x_baru = random.randint(0, dunia.lebar - 1)
                        y_baru = random.randint(0, dunia.tinggi - 1)
                        
                        if dunia.bisa_dilewati(x_baru, y_baru):
                            dunia.hapus_entity(pemain.posisi.x, pemain.posisi.y)
                            pemain.posisi = Posisi(x_baru, y_baru)
                            dunia.tambah_entity(x_baru, y_baru, pemain, "player")
                            print(f"Teleportasi ke ({x_baru}, {y_baru})!")
                            break
                    else:
                        print("Teleportasi gagal! Tidak menemukan lokasi yang aman.")
                else:
                    # Cari monster di sekitar untuk diserang dengan sihir
                    monster_ditemukan = False
                    for dx in range(-3, 4):
                        for dy in range(-3, 4):
                            x_target, y_target = pemain.posisi.x + dx, pemain.posisi.y + dy
                            entity, tipe = dunia.dapatkan_entity(x_target, y_target)
                            
                            if tipe in ["monster", "boss"]:
                                monster_ditemukan = True
                                kerusakan_nyata = entity.terima_kerusakan(hasil)
                                print(f"{nama_sihir} mengenai {entity.nama} dan mengakibatkan {kerusakan_nyata} kerusakan!")
                                
                                if entity.stats.kesehatan <= 0:
                                    print(f"{entity.nama} dikalahkan!")
                                    item_terjatuh = entity.jatuhkan_item()
                                    
                                    for item_id, kuantitas in item_terjatuh.items():
                                        item = DATABASE_ITEM[item_id]
                                        pemain.tambah_item(item, kuantitas)
                                        print(f"Mendapatkan {item.nama} x{kuantitas}")
                                    
                                    # Perbarui quest
                                    pemain.perbarui_quests(JenisQuest.BUNUH, entity.nama)
                                    
                                    # Catat jumlah bunuh
                                    pemain.jumlah_bunuh[entity.nama] = pemain.jumlah_bunuh.get(entity.nama, 0) + 1
                                    
                                    # Beri EXP
                                    exp_didapat = entity.stats.tingkat * 20
                                    pemain.tambah_exp(exp_didapat)
                                    print(f"Mendapatkan {exp_didapat} EXP!")
                                    
                                    dunia.hapus_entity(x_target, y_target)
                    
                    if not monster_ditemukan and nama_sihir != "sembuh":
                        print("Tidak ada target untuk sihir!")
        
        elif perintah[0] == "pakai" and len(perintah) > 1:
            try:
                item_id = int(perintah[1])
                pemain.gunakan_item(item_id)
            except ValueError:
                print("ID item harus berupa angka.")
        
        elif perintah[0] == "perlengkapi" and len(perintah) > 1:
            try:
                item_id = int(perintah[1])
                pemain.perlengkapi_item(item_id)
            except ValueError:
                print("ID item harus berupa angka.")
        
        elif perintah[0] == "lepas" and len(perintah) > 1:
            slot = perintah[1]
            pemain.lepas_item(slot)
        
        elif perintah[0] == "inventaris":
            print("\n=== INVENTARIS ===")
            if not pemain.inventaris:
                print("Inventaris kosong.")
            else:
                for item_id, (item, kuantitas) in pemain.inventaris.items():
                    print(f"{item_id}: {item.nama} x{kuantitas} - {item.deskripsi}")
            
            print("\n=== DIPERLENGKAPI ===")
            for slot, item in pemain.diperlengkapi.items():
                if item:
                    print(f"{slot}: {item.nama}")
                else:
                    print(f"{slot}: Kosong")
        
        elif perintah[0] == "quest":
            print("\n=== QUESTS ===")
            if not pemain.quests:
                print("Tidak ada quest aktif.")
            else:
                for i, quest in enumerate(pemain.quests):
                    status = "Selesai" if quest.selesai else f"Progres: {quest.jumlah_sekarang}/{quest.jumlah_target}"
                    print(f"{i+1}: {quest.nama} - {quest.deskripsi} [{status}]")
        
        elif perintah[0] == "bicara":
            npc_ditemukan = False
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    if dx == 0 and dy == 0:
                        continue
                    
                    x_target, y_target = pemain.posisi.x + dx, pemain.posisi.y + dy
                    entity, tipe = dunia.dapatkan_entity(x_target, y_target)
                    
                    if tipe == "npc":
                        npc_ditemukan = True
                        print(entity.bicara())
                        
                        if entity.quest and not entity.quest.selesai and entity.quest not in pemain.quests:
                            terima = input("Terima quest ini? (ya/tidak) ").strip().lower()
                            if terima == "ya":
                                pemain.tambah_quest(entity.quest)
                                print("Quest diterima!")
            
            if not npc_ditemukan:
                print("Tidak ada NPC di sekitar.")
        
        elif perintah[0] == "tempatkan" and len(perintah) > 2:
            if perintah[1] == "bom":
                try:
                    item_id = int(perintah[2])
                    pemain.tempatkan_bom(item_id, dunia)
                except ValueError:
                    print("ID item harus berupa angka.")
            
            elif perintah[1] == "jebakan":
                try:
                    item_id = int(perintah[2])
                    pemain.tempatkan_jebakan(item_id, dunia)
                except ValueError:
                    print("ID item harus berupa angka.")
        
        elif perintah[0] == "status":
            print("\n=== STATUS PEMAIN ===")
            print(f"Nama: {pemain.nama}")
            print(f"Level: {pemain.stats.tingkat}")
            print(f"HP: {pemain.stats.kesehatan}/{pemain.stats.kesehatan_maks}")
            print(f"Stamina: {pemain.stats.stamina}/{pemain.stats.stamina_maks}")
            print(f"Mana: {pemain.stats.mana}/{pemain.stats.mana_maks}")
            print(f"Serangan: {pemain.stats.serangan} + {pemain.diperlengkapi['senjata'].nilai if pemain.diperlengkapi['senjata'] else 0}")
            print(f"Pertahanan: {pemain.stats.pertahanan} + {pemain.diperlengkapi['zirah'].nilai if pemain.diperlengkapi['zirah'] else 0}")
            print(f"Serangan Sihir: {pemain.stats.serangan_sihir}")
            print(f"EXP: {pemain.stats.exp}/{pemain.dapatkan_exp_untuk_naik_level()}")
            print(f"Emas: {pemain.emas}")
            
            print("\n=== SKILL ===")
            for skill, dikuasai in pemain.skill.items():
                if dikuasai:
                    print(f"{skill.replace('_', ' ').title()}: Level {pemain.tingkat_skill[skill]}")
            
            print("\n=== STATISTIK PEMBUNUHAN ===")
            for monster, jumlah in pemain.jumlah_bunuh.items():
                print(f"{monster}: {jumlah}")
        
        elif perintah[0] == "simpan":
            print("Fitur penyimpanan belum diimplementasikan.")
        
        elif perintah[0] == "muat":
            print("Fitur pemuatan belum diimplementasikan.")
        
        elif perintah[0] == "keluar":
            konfirmasi = input("Apakah Anda yakin ingin keluar? (ya/tidak) ").strip().lower()
            if konfirmasi == "ya":
                print("Terima kasih telah bermain!")
                break
        
        elif perintah[0] == "bantuan":
            tampilkan_bantuan()
        
        else:
            print("Perintah tidak dikenali. Ketik 'bantuan' untuk melihat daftar perintah.")
        
        # Gerakkan monster dan NPC
        for pos, (entity, tipe) in list(dunia.entities.items()):
            if tipe == "monster" or tipe == "boss":
                entity.bergerak(dunia, (pemain.posisi.x, pemain.posisi.y))
            elif tipe == "npc":
                entity.bergerak(dunia)
        
        # Periksa jika pemain mati
        if pemain.stats.kesehatan <= 0:
            print("Anda telah dikalahkan! Game over.")
            break

if __name__ == "__main__":
    main()