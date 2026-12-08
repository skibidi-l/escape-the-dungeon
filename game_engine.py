from unicodedata import name
from urllib import response
from enum import Enum
import game
import random

class GameState:
    NOT_STARTED = "not_started"
    CHAR_CREATION = "character_creation"
    EXPLORATION = "exploration"
    COMBAT = "combat"
    COMPLETED = "completed"
    GAME_OVER = "game_over"

    def __init__(self, game_engine: 'GameEngine'):
        self.game_engine = game_engine
        self.available_actions = []

    def get_available_actions(self):
        return f"Available actions: {', '.join(self.available_actions)}"

    def response_to_command(self, command: str):
        pass


    

class NotStartedState(GameState):
    def __init__(self, game_engine: 'GameEngine'):
        super().__init__(game_engine)
        self.game_engine.init_map()
        self.available_actions = ["start"]

    def response_to_command(self, command: str) -> dict:
        if command == "start":
            response = "Welcome to Escape the Dungeon! Your adventure begins now."
            next_state = CharacterCreationState(self.game_engine)

            return {
                "game_response": response,


                "next_state": next_state
                    }
        else:
            return {"game_response": "Please type 'start' to begin your adventure!"}
        
class CharacterCreationState(GameState):
    def __init__(self, game_engine: 'GameEngine'):
        super().__init__(game_engine)
        self.available_actions = []

    
    def response_to_command(self, command: str) -> dict:

        response = "Character creation is complete. Your adventure begins now..."
        next_state = ExplorationState(self.game_engine)
        response += "\n\n" + next_state.get_available_actions()
        character_update = self.game_engine.player.get_status()
        room_status = self.game_engine.get_room_status()

        return {
                "game_response": response,
                "next_state": next_state,
                "character_update": character_update,
                "status_update": room_status
            }

class ExplorationState(GameState):
    def __init__(self, game_engine: 'GameEngine'):
        super().__init__(game_engine)
        self.available_actions = ["go [direction]", "take [item]", "use [item]", "stats", "exit", "inventory", "equip [weapon/armor]"]

    def response_to_command(self, command: str) -> dict:

        next_state = self 
        result = {}

        if command.startswith("go"):
            direction = command.split()[1].lower()
            result = self._go_to(direction)
        
        elif command.startswith("take"):
            item = command.removeprefix("take ").lower()
            result = self._take(item)
        
        elif command.startswith("use "):
            item = command.removeprefix("use ").lower()
            result = self._use(item)
        
        elif command == "inventory":
            result = self._inventory()
        
        elif command.startswith("equip "):
            equip_item = command.removeprefix("equip ")
            result = self._equip(equip_item)

        else:
            return {
                "game_response": "Invalid command. Please choose a valid action.\n\n" + self.get_available_actions()
            }

        response = result["game_response"]
        if "next_state" in result:
            next_state = result["next_state"]

        response += "\n\n" + next_state.get_available_actions()
        response += "\n\nwhat do you want to do?"
        character_update = self.game_engine.player.get_status()
        room_status = self.game_engine.get_room_status()
        return {
            "game_response": response,
            "next_state": next_state,
            "character_update": character_update,
            "status_update": room_status
        }
    
    def _go_to(self, direction: str) -> dict:
        response = self.game_engine.go_to(direction)
        next_state = self

        if self.game_engine.is_encounter():
            next_state = CombatState(self.game_engine)
            #self.game_engine.enemy = random.choice(self.game_engine.monsters)
            response += f"\n\nAs you enter the {self.game_engine.map.current_room.name}, you encounter a {self.game_engine.enemy.name}!"
        elif self.game_engine.map.current_room.name == "Exit":
            next_state = CompletedState(self.game_engine)
            response += "\n\nCongratulations! You have successfully escaped the dungeon and completed your adventure!"
        
        return {
            "game_response": response,
            "next_state": next_state
        }


    def _take(self, item: str) -> dict:
        response = self.game_engine.take(item)
        return {
            "game_response": response,
        }

    def _use(self, item: str) -> dict:
        response = self.game_engine.use(item)
        return {
            "game_response": response,
        }

    def _inventory(self) -> dict:
        response = self.game_engine.show_inventory()
        return {
            "game_response": response,
        }

    def _equip(self, equip_item: str) -> dict:
        response = self.game_engine.equip(equip_item)
        return {
            "game_response": response,
        }

class CombatState(GameState):
    def __init__(self, game_engine: 'GameEngine'):
        super().__init__(game_engine)
        self.available_actions = ["attack", "use [item]", "dodge", "cast-spell [Spell]", "use-skill [skill]"]

    def response_to_command(self, command: str) -> dict:
        next_state = self
        result = {}
        
        if command == "attack":
            result = self._attack()
        elif command.startswith("use "):
            consumable_item = command.removeprefix("use ").lower()
            result = self._use(consumable_item)
        elif command == "dodge":
            result = self._dodge()
        elif command.startswith("cast-spell"):
            spell_name = command.removeprefix("cast-spell ").strip()
            result = self._cast_spell(spell_name)
        elif command.startswith("use-skill"):
            skill_name = command.removeprefix("use-skill ").strip()
            result = self._use_skill(skill_name)
        else:
            return{
                "game_response": "Invalid command. Please choose a valid action.\n\n" + self.get_available_actions()
            }

        response = result["game_response"]
        if self.game_engine.is_in_combat():
            monster_attack_result = self._monster_attack()
            response += "\n\n" + monster_attack_result["game_response"]
            if not self.game_engine.player.is_alive():
                response += "\n\nYou have been defeated by the enemy...GAME OVER!"
                next_state = GameOverState(self.game_engine)
        elif self.game_engine.player.is_alive():
            response += "\n\nYou have defeated the enemy!"
            response += "\n\n" + self.game_engine.end_combat()
            next_state = ExplorationState(self.game_engine)
        else:
            response += "\n\nYou have been defeated by the enemy...GAME OVER!"
            next_state = GameOverState(self.game_engine)


        if "next_state" in result:
            next_state = result["next_state"]
        response += "\n\n" + next_state.get_available_actions()
        response += "\n\nwhat do you want to do?"
        character_update = self.game_engine.player.get_status()
        if isinstance(next_state, CombatState):
            room_status = self.game_engine.get_combat_status()
        else:
            room_status = self.game_engine.get_room_status()
        return {
            "game_response": response,
            "next_state": next_state,
            "character_update": character_update,
            "status_update": room_status
        }

    def _attack(self) -> dict:
        response = self.game_engine.attack()
        return {
            "game_response": response
        }
    
    def _cast_spell(self, spell_name: str) -> dict:
        response = self.game_engine.cast_spell(spell_name)
        return {
            "game_response": response
        }
        
    def _use_skill(self, skill_name: str) -> dict:
        response = self.game_engine.use_skill(skill_name)
        return {
            "game_response": response
        }
    
    def _dodge(self) -> dict:
        response = self.game_engine.dodge()
        return {
            "game_response": response
        }
    
    def _monster_attack(self) -> dict:
        response = self.game_engine.monster_attack()
        return {
            "game_response": response
        }
class CompletedState(GameState):
    def __init__(self, game_engine: 'GameEngine'):
        super().__init__(game_engine)
        self.available_actions = ["restart"]

    def response_to_command(self, command: str) -> dict:
        if command == "restart":
            next_state = NotStartedState(self.game_engine)
            response = "Game restarted. Type 'start' to begin your adventure!"
            return {
                "game_response": "Game complete! Type 'start' to begin a brand new adventure.",
                "next_state": next_state
            }
        else:
            return {
                "game_response": "Invalid response, Please type 'restart' to start a new game!"
            }

class GameOverState(GameState):
    def __init__(self, game_engine: 'GameEngine'):
        super().__init__(game_engine)
        self.available_actions = ["restart"]

    def response_to_command(self, command: str) -> dict:
        if command == "restart":
            next_state = NotStartedState(self.game_engine)
            response = "Game restarted. Type 'start' to begin your adventure!"
            return {
                "game_response": "Game restarted. Type 'start' to begin your adventure!",
                "next_state": next_state
            }
        else:
            return {
                "game_response": "Invalid response, Please type 'restart' to start a new game!"
            }

class Room:
    
    def __init__(self, name: str, description: str, item: str = None, encounter: bool = False, entry_event: callable = None):
        self.name = name
        self.description = description
        self.item = item
        self.encounter = encounter
        self.connections = {}
        self.entry_event = entry_event

    def connect(self, direction: str, room: Room, locked: bool = False):
        self.connections[direction] = {"room":room, "locked": locked}

    def trigger_entry_event(self, player):
        if self.entry_event:
            self.entry_event(self, player)

class Direction(Enum):
    NORTH = "north"
    SOUTH = "south"
    EAST = "east"
    WEST = "west"

class Map:
    reverse_direction = {
                    Direction.NORTH: Direction.SOUTH,
                    Direction.SOUTH: Direction.NORTH,
                    Direction.EAST: Direction.WEST,
                    Direction.WEST: Direction.EAST
                }  
    def __init__(self):
        self.rooms = {}
        self._current_room = None
        self._player = None

    def add_room(self, name: str, room: Room):
        self.rooms[name] = room

    def get_room(self, name: str) -> Room:
        return self.rooms.get(name)

    def connect_rooms(self, from_room: 'Room', direction: str, to_room: Room, locked: bool = False):
            from_room.connect(direction, to_room, locked)

            if direction in Map.reverse_direction:
                to_room.connect(Map.reverse_direction[direction], from_room)

    def unlock_room(self, from_room: 'Room', direction: str):
        if direction in from_room.connections:
            from_room.connections[direction]["locked"] = False
            from_room.description = from_room.description.replace('locked', 'unlocked')
            if direction in Map.reverse_direction:
                to_room = from_room.connections[direction]["room"]
                to_room.connections[Map.reverse_direction[direction]]["locked"] = False

    @property
    def current_room(self):
        return self._current_room

    @current_room.setter
    def current_room(self, room: Room):
        if self._player:
            room.trigger_entry_event(self._player)
        self._current_room = room

def enter_armory(armory: Room, player: game.PlayerCharacter):
    if player.character_class == "Mage":
        armory.description = "a room filled with disfugured trinkets and weapons, with the only noteworthy artifact being a staff with a faint glow buried under rubble"
        armory.item = "moderate staff of magiks"
    if player.character_class == "Rogue":
        armory.description = "a room filled with disfugured trinkets and weapons, with the only noteworthy artifact being a cresent shaped dagger being held inside a dusty case"
        armory.item = "the cresent dagger"
    if player.character_class == "Warrior":
        armory.description = "a room filled with disfugured trinkets and weapons, with the only noteworthy artifact being a surprisingly well kept longsword, with gold trimmings and a ruby encrusted hilt, resting on a mossy pedestal in the center of the room"
        armory.item = "shackled holy longsword"
class GameEngine:
    def connect_rooms(self, from_room: 'Room', direction: str, to_room: Room, locked: bool = False):
        from_room.connect(direction, to_room, locked)
        reverse_direction = {
            Direction.NORTH: Direction.SOUTH,
            Direction.SOUTH: Direction.NORTH,
            Direction.EAST: Direction.WEST,
            Direction.WEST: Direction.EAST
        }
        
        if direction in reverse_direction:
            to_room.connect(reverse_direction[direction], from_room)

    def init_map(self):
        self.current_room = "Cell"
        prison_cell = Room(name="Cell", description="A cold, dark cell. The door is locked.", item='key')
        hallway = Room(name="Hallway", description="A dim hallway that leads to a heavy iron gate that acts as a roadblock to the northword path.", encounter=True)
        armory = Room(name="Armory", description="", entry_event=enter_armory, encounter=True)
        dungeon_exit = Room(name="Exit", description="A ancient door that is riddled with arcane symbols, it seems to be locked with a magical seal.")


        self.connect_rooms(prison_cell, Direction.EAST, hallway, locked=True)
        self.connect_rooms(hallway, Direction.NORTH, armory)
        self.connect_rooms(armory, Direction.EAST, dungeon_exit)

        self.map = Map()
        self.map.add_room("Cell", prison_cell)
        self.map.add_room("Hallway", hallway)
        self.map.add_room("Armory", armory)
        self.map.add_room("Exit", dungeon_exit)
        self.map.current_room = self.map.get_room("Cell")

        

    def __init__(self):
        self.player = None
        self.init_map()

        skeleton_monster = game.NonPlayerCharacter("skeleton","undead",game.Attributes(4, 2, 0))
        skeleton_monster.equip_armor(game.Armor("leather armor","leather armor"))
        skeleton_monster.equip_weapon(game.Weapon("iron sword","1d6"))
        goblin_monster = game.NonPlayerCharacter("goblin","goblin",game.Attributes(3, 4, 0))
        goblin_monster.equip_armor(game.Armor("leather armor","leather armor"))
        goblin_monster.equip_weapon(game.Weapon("club","1d6"))
        zombie_monster = game.NonPlayerCharacter("zombie","undead",game.Attributes(5, 1, 0))
        zombie_monster.equip_armor(game.Armor("cloth armor","cloth armor"))
        zombie_monster.equip_weapon(game.Weapon("claws","1d4"))
        DRAGON_monster= game.NonPlayerCharacter("DRAGON","dragon",game.Attributes(20,10,5))
        DRAGON_monster.equip_armor(game.Armor("dragon scale","dragon scale"))
        DRAGON_monster.equip_weapon(game.Weapon("fire breath","3d6"))

        self.monsters = [skeleton_monster,goblin_monster,zombie_monster,DRAGON_monster]
        self.state = NotStartedState(self)
        self.enemy = None

        self.loot_list = [
            game.Armor("White Leather Armor", "leather armor"), 
            game.HealthPotion("Small Health Potion", 10),
            game.Weapon("Sword", "1d6"), 
            game.Weapon("Dagger", "1d4"), 
            game.HealthPotion("Small Health Potion", 10),
            game.Weapon("Staff", "1d4"), 
            game.Weapon("Mace", "1d6"), 
            game.Weapon("Axe", "1d6"),
            game.HealthPotion("Small Health Potion", 10),
            game.HealthPotion("Medium Health Potion", 20),
            game.ThrowingKnife("Throwing Knife", "2d4"),
        ]
        
        self.has_dodged = False

    def response_to_command(self,command: str) -> str:
        command = command.strip()
        result = self.state.response_to_command(command)
        if "next_state" in result:
            self.state = result["next_state"]
        return result

    def create_player(self, name: str, character_class: str):
        if character_class == "Warrior":
            self.player = game.PlayerCharacter(name, character_class, game.Attributes(30, 6, 1))
            self.player.equip_armor(game.Armor("chainmail", "chainmail"))
            self.player.equip_weapon(game.Weapon("longsword", "1d8"))

            power_strike_skill = game.Skill("Power Strike", "9d15", 150)
            self.player.learn_skill(power_strike_skill)

        elif character_class == "Rogue":
            self.player = game.PlayerCharacter(name, character_class, game.Attributes(14, 18, 1))
            self.player.equip_armor(game.Armor("leather armor", "leather armor"))
            self.player.equip_weapon(game.Weapon("dagger", "1d4"))

            backstab_skill = game.Skill("Backstab", "5d25", 200)
            self.player.learn_skill(backstab_skill)

        elif character_class == "Mage":
            self.player = game.PlayerCharacter(name, character_class, game.Attributes(4, 4, 13))
            self.player.equip_armor(game.Armor("cloth armor", "cloth armor"))
            self.player.equip_weapon(game.Weapon("staff", "1d4"))

            fireball_spell = game.Spell("Fireball", "11d18", 100)
            self.player.learn_spell(fireball_spell)

        else:
            self.player = game.PlayerCharacter(name, "Warrior", game.Attributes(30, 6, 1))
            self.player.equip_armor(game.Armor("chainmail", "chainmail"))
            self.player.equip_weapon(game.Weapon("longsword", "1d8"))

        self.map._player = self.player


    def get_combat_status(self) -> str:
        combat_status = f"You are in combat with a {self.enemy.name} in the {self.map.current_room.name}.\n\nHealth: {self.enemy.current_health}/{self.enemy.max_health}"
        return combat_status
    
    def get_room_status(self) -> str:
        room_status = f"You are in the {self.map.current_room.name}. {self.map.current_room.description}"
        if self.map.current_room.item != None:
            room_status += f" You see a {self.map.current_room.item} here."
        return room_status
    
    def go_to(self, direction: str) -> str:
        try:
            direction_enum = Direction(direction)
        except ValueError:
            return direction + " is not a valid direction. Please choose from north, south, east, or west."

        if direction_enum in self.map.current_room.connections:
            if self.map.current_room.connections[direction_enum]["locked"]:
                response = "The door is locked. You need to find a key to open it."
            else:
                self.map.current_room = self.map.current_room.connections[direction_enum]['room']
                response = f"You move {direction} to the {self.map.current_room.name}."
                if self.is_encounter():
                    self.enemy = random.choice(self.monsters)
                    self.player.start_combat()
                    
                

            return response
        else:
            return "You can't go that way!"
        
    def is_encounter(self) -> bool:
        return self.map.current_room.encounter

    def take(self, item: str) -> str:
        if self.map.current_room.item == item:
            self.player.inventory.append(game.QuestItem(self.map.current_room.item))
            self.map.current_room.item = None
            return f"you have taken the {item}."
        else:
            return "invalid item, please try again."
        
    def use(self, item: str) -> str:
        if self.player.is_in_inventory(item):
            if item.lower() == "key" and self.map.current_room.name == "Cell":
                self.player.use_item('key')
                self.map.current_room.connections[Direction.EAST]["locked"] = False
                self.map.current_room.description = self.map.current_room.description.replace("The door is locked.", "The door is unlocked.")
                return "You use the key to unlock the cell door."

                #self.rooms["Cell"]["east"] = "Hallway"
                #self.rooms['Cell']['description'] = self.rooms['Cell']['description'].replace("The door is locked.", "The door is unlocked.")
                #return "You use the key to unlock the cell door."
            else:
                self.player.use_item(item)
                return f"You use the {item}."
        else:
            return f"you don't have the {item} in your inventory."
        
    def show_inventory(self) -> str:
        if self.player.inventory:
            inventory_list = "\n".join(f"- {item}" for item in self.player.inventory)
            return f"Your inventory contains...: \n{inventory_list}"
        else:
            return "Your inventory is empty."
        
    def equip(self, equip_item) -> str:
        if self.player.is_in_inventory(equip_item):
            is_equip_successful = self.player.equip(equip_item)
            if is_equip_successful:
                return f"You have equipped the {equip_item}."
            else:
                return f"You can't equip the {equip_item}."
        else:
            return f"you don't have the {equip_item}in your inventory."
        
    def attack(self) -> str:
        damage = self.player.attack(self.enemy)
        response = f"you swing you {self.player.equipments.weapon.name} and deal {damage} damage to the {self.enemy.name}."
        if self.enemy.current_health <= 0:
            response += f"\n\nThe {self.enemy.name} has been mutilated to oblivion by your hand, YOU WIN!!!"
        return f"You swing your weapon and deal {damage} damage to the {self.enemy.name}."
    
    def dodge(self) -> str:
        self.has_dodged = self.player.dodge()
        if self.has_dodged:
            return f"You successfully dodged the {self.enemy.name}'s attack!"
        else:
            return f"You clumsily trip as you try to dodge, causing you to to take damage from the {self.enemy.name}'s attack."

    def monster_attack(self) -> str:
        if self.enemy.is_alive():
            if self.has_dodged:
                self.has_dodged = False
                return ""
            else:
                damage = self.enemy.attack(self.player)
                return f"The {self.enemy.name} attacks you and deals {damage} damage."
        return ""
    
    def is_in_combat(self) -> bool:
        if self.player is None or self.enemy is None:
            return False
        if not self.player.is_alive():
            return False
        if not self.enemy.is_alive():
            return False
        return True
        
    def end_combat(self):
        looted_items = game.loot_roll(self.loot_list)
        loot_gold = game.roll_dice(number_of_dice=5, sides_per_die=4)

        response = f"The {self.enemy.name} dropped {looted_items} and {loot_gold} golds! CONGRATS!"
        self.player.inventory.extend(looted_items)
        self.player.gold += loot_gold

        self.map.current_room.encounter = False
        self.enemy = None
        return response
    
    def cast_spell(self, spell_name: str) -> str:
        if self.player.has_learned_spell():
            return self.player.cast_spell(spell_name, self.enemy)
        else:
            return "You haven't learned any spells yet."
        
    def use_skill(self, skill_name: str) -> str:
        if self.player.has_learned_skill():
            return self.player.use_skill(skill_name, self.enemy)
        else:
            return "You haven't learned any skills yet."
  