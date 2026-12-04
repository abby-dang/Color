from nailmanagement.app.db.supabase_client import supabase
import time
from nailmanagement.app.services.utils import convert_date, hash_pin, verify_pin, valid_phone, valid_email, valid_weekdays, verify_date_format, convert_date_time
from nailmanagement.app.services.db_helpers import get_user_id, get_owner_id, is_owner, is_tech, is_user
from nailmanagement.app.services.techs import Techs
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
class Shops:
    def __init__(self):
        self.supabase = supabase
    #EDITING SHOP INFO
    def register_shop(self, name: str, phone: str, pin: str, address: str, open_t: time, close_t: time, email: str, close_d: str, open_d: str, uuid: str):
        """
        Registers shop by inserting shop information into the database table

        Args:
            name (str): Shop name
            phone (str): Shop contact phone number
            pin (str): Shop pin for authorization to insert information
            address (str): The physical address of the shop
            open_t (time): When the shop opens
            close_t (time): When the shop closes
            email (str): Shop contact email
            close_d (str): a string of abbreviated days separated by commas when the shop is closed
            open_d (str): a string of abbreviated days separated by commas when the shop is open
            uuid (str): the owner's UUID
        
        Returns:
            dict: Newly registered shop record 
        
        Raises: 
            ValueError: If the user already exists
            Exception: If database insert fails
        """
        if not is_user(uuid):
            raise ValueError("User not found")
        #CHECK NAME
        if len(name) > 100:
            raise ValueError("Name of shop is too long")
        
        #CHECK PHONE NUMBER

        if not valid_phone(phone):
            raise ValueError("Phone number incorrect format")
        
        if len(pin) != 5:
            raise ValueError("PIN must be exactly 5 digits")

        if not valid_email(email):
            raise ValueError("Email is in the incorrect format")

        if len(close_d) > 16 or len(open_d) > 16:
            raise ValueError("Invalid input")

        if not valid_weekdays(open_d) or not valid_weekdays(close_d):
            raise ValueError("Invalid days for closing or opening days")
        
        hashed_pin = hash_pin(pin)
       

        try:
            user_id = get_user_id(uuid)
            response = (
                supabase.table("shops")
                .insert({"name": name, "phone": phone, "pin": hashed_pin, "address": address, "open_t": open_t, "close_t": close_t, "email": email, "close_d": close_d, "open_d": open_d, "owner_id": user_id})
                .execute()
                )
            
            return response.data[0]
        except Exception as e:
        
            print("Error registering shop")

            raise e
    #VIEWABLE TO OWNER
    def get_owner_shops(self, uuid: str, ownerID: int) -> list:
        """
        Returns a list of shops

        Args:
            uuid (str): user identification
            ownerID (int): owner identification number

        Returns:
            list: of the shop_id and name

        Raises: 
            Exception: if invalid access or query fails 
        """
        try:
            userID = get_user_id(uuid)
            print(f"User ID: {userID}")
            if userID == -1:
                raise ValueError("User not found")

            if userID != ownerID:
                raise ValueError("Invalid access")

            #TODO: EDIT TO ALLOW PHOTO RETRIEVAL
            response = (
                supabase.table("shops")
                .select("shop_id, name, address, email, phone, open_t, close_t, open_d, close_d")
                .eq("owner_id", ownerID)
                .execute()
            )

            return response.data
        
        except Exception as e:
            print(f"Error retrieving shop info for owner_id {ownerID}")
            raise e

    #VIEWABLE TO PUBLIC, OWNER, AND TECHS
    def get_shop_info(self, shopID: int, uuid: str = None) -> dict:
        """
        Retrieves shop information

        Args: 
            uuid (str): user identification
            shopID (int): shop identification number

        Returns:
            dict: containing the shop_id, name, address, email, phone, opne_t, close_t, open_d, close_d
        
        Raises: 
            Exception: if the shopID is invalid or query error
        """
        try:
            #check if user is owner or tech
            if uuid is not None:
                userID = get_user_id(uuid)

                if userID == -1:
                    raise ValueError("User not found")

                ownerID = get_owner_id(shopID)

                if(ownerID == userID) or (is_tech(userID, shopID)):
                    response = (
                        supabase.table("shops")
                        .select("shop_id, owner_id, name, address, email, phone, open_t, close_t, open_d, close_d")
                        .eq("shop_id", shopID)
                        .execute()
                    )
                    if not response.data: 
                        raise ValueError("Shop not found")

                    return response.data[0]
            
            response = (
                supabase.table("shops")
                .select("name, address, email, phone, open_t, close_t, open_d, close_d")
                .eq("shop_id", shopID)
                .execute()
            )

            if not response.data: 
                raise ValueError("Shop not found")

            return response.data[0]
    
        except Exception as e:

            print(f"Error retrieving shop information for {shopID}")

            raise e

    #TODO: MOVE TO COMMISSIONS FILE
    #FETCHING SHOP INFO 
    #ONLY OWNER CAN VIEW
    def get_shop_commission_total(self, shopID: int, uuid: str) -> float:
        """
        Get the total commissions of techs associated with the shop

        Args:
            shopID (int): shop identification number
            uuid: user identification

        Returns:
            float: the total commission 
        
        Raises: 
            Exception: if invalid access or query error
        """
        try:
            userID = get_user_id(uuid)

            if userID == -1:
                raise ValueError("User not found")
            
            ownerID = get_owner_id(shopID)

            if(ownerID != userID):
                raise ValueError("Invalid Access")
            
            response = (
                supabase.table("commissions")
                .select("service_amount")
                .eq("shop_id", shopID)
                .execute()
            )

            
            if len(response.data) < 1:
                return 0

            else:
                total = 0
                for commission in response.data:
                    total += float(commission["service_amount"])
                return total
            
        except Exception as e:

            print(f"Error retrieving commissions for shop {shopID}")

            raise e

    #VIEWABLE TO PUBLIC,OWNER, AND TECHS
    def get_shop_techs(self, shopID: int) -> list:
        """
        Retrieves a list of all techs associated with a shop

        Args:
            uuid (str): user identification
            shopID (int): shop identification number
        
        Returns:
            list: of user identification numbers

        Raises:
            Exception: if query issues
        """

        try:
            response = (
                supabase.table("techs")
                .select("tech_id, users(first_name)")
                .eq("shop_id", shopID)
                .execute()
            )


            return [
                {
                    "tech_id": tech["tech_id"],
                    "name": tech["users"]["first_name"]  
                }
                for tech in response.data
            ]

        except Exception as e:

            print(f"Error retrieving nail techs for shop {shopID}")

            raise e
          
    #VIEWABLE TO PUBLIC
    def get_shop_skills(self, shopID: int) -> list:
        """
        Retrieves a list of all shop skills
        
        Args:
            uuid(str): user identification
            shopID(int): shop identification number

        Returns:
            list: a list of skill names
        
        Raises:
            Exception: If querying fails
        """
        try:
            
            response = (
                supabase.table("shop_skills")
                .select("skills(name), shop_skill_id")
                .eq("shop_id", shopID)
                .execute()
            )

            return response.data

        except Exception as e:

            print(f"Error retrieving shop skills for shop {shopID}")

            raise e

    #OWNER ONLY
    def add_shop_skill(self, uuid: str,shopID: int, skillID: int) -> dict:
        """
        Adds a skill to a shop

        Args:
            uuid (str): user identification
            shopID (int): shop identification number
            skillID (int): skill identification number
        
        Returns:
            dict: the newly added shop skill record
        
        Raises:
            Exception: if querying fails
        """
        try:
            userID = get_user_id(uuid)
            if userID == -1:
                raise ValueError("User not found")
            
            ownerID = get_owner_id(shopID)

            if(ownerID != userID):
                raise ValueError("Invalid access")

            response = (
                supabase.table("shop_skills")
                .insert({"shop_id": shopID, "skill_id": skillID})
                .execute()
            )

            return response.data[0]

        except Exception as e:

            print(f"Error adding skill {skillID} to shop {shopID}")

            raise e

    #OWNER ONLY
    def remove_shop_skill(self, uuid: str, shopID: int, shop_skill_id: int) -> dict:
        """
        Removes a skill from a shop

        Args:
            uuid (str): user identification
            shopID (int): shop identification number
            skillID (int): skill identification number
        Returns:
            dict: the removed shop skill record 
        """
        try:
            userID = get_user_id(uuid)
            if userID == -1:
                raise ValueError("User not found")
            
            ownerID = get_owner_id(shopID)

            if(ownerID != userID):
                raise ValueError("Invalid access")
            
            response = (
                supabase.table("shop_skills")
                .delete()
                .eq("shop_id", shopID)
                .eq("shop_skill_id", shop_skill_id)
                .execute()
            )

            return response.data[0]

        except Exception as e:

            print(f"Error removing skill {shop_skill_id} from shop {shopID}")

            raise e


    #OWNER ONLY
    def update_shop_info(self, uuid: str, shopID: int, pin: str, name: str, phone: str, address: str, email: str, open_t: time, close_t: time, close_d: str, open_d: str):
        """
        Updates shop information for a given shop

        Args:
            uuid (str): user identification
            shopID (int): shop identification number
            pin (str): shop PIN for verification
            name (str): name of the shop
            phone (str): shop phone number
            address (str): shop address
            email (str): shop email
            open_t (time): opening time of the shop
            close_t (time): closing time of the shop
            close_d (str): comma separated days the shop is closed (e.g. 's,sat')
            open_d (str): comma separated days the shop is open (e.g. 'm,t,w,th,f')

        Returns:
            dict: updated shop record

        Raises:
            ValueError: if user is not the shop owner
            ValueError: if any input validation fails
            ValueError: if the wrong pin was entered
            Exception: if update query fails
        """

        try:
            #extract pin and owner_id
            data = (
                supabase.table("shops")
                .select("owner_id, pin")
                .eq("shop_id", shopID)
                .execute().data[0]
            )
            if not data:
                raise ValueError("Shop not found")
            
            user_id = get_user_id(uuid)
            if user_id == -1:
                raise ValueError("User not found")

            if data["owner_id"] != user_id:
                raise ValueError("Unauthorized access")
    
            if not verify_pin(pin, data["pin"]):
                raise ValueError("Invalid pin")
            
            response = (
                supabase.table("shops")
                .update({
                    "name": name,
                    "phone": phone,
                    "address": address,
                    "email": email,
                    "open_t": open_t,
                    "close_t": close_t,
                    "open_d": open_d,
                    "close_d": close_d
                })
                .eq("shop_id", shopID) #always filter before executing update!!!!
                .execute()
            )

            return response
        except Exception as e:
            print(f"There was an issue updating shop information for {shopID}")
            raise e

    

    def add_new_tech(self, uuid: str, shop_id: int, email: str, commission_rate: int):
        """
        Adds a new tech to the shop. If the tech already exists, they will be added to the shop. If not, an invitation will be sent to the provided email.
        
        Args:
            uuid (str): user identification
            shop_id (int): shop identification number
            email (str): email of the tech to be added
            commission_rate (int): commission rate for the tech
            
        Returns:
            dict: If the tech already exists, returns the response from registering the tech. If not, returns a message indicating that an invitation was sent.
        Raises:
            ValueError: If the user is not found or if the user does not have access to the shop.
            Exception: If there is an issue with the database query or invitation process.
        """
        try:
            user_id = get_user_id(uuid)
            if user_id == -1:
                raise ValueError("User not found")

            owner_id = get_owner_id(shop_id)
            if owner_id != user_id:
                raise ValueError("Invalid access")
            
            data = (
                supabase.table("users")
                .select("user_id")
                .eq("email", email)
                .execute().data
            ) 

            if data:
                user_id = data[0]["user_id"]
                tech = Techs()
                response = tech.register_tech(shop_id, user_id, commission_rate)
                return response
            
            else:

                invite = supabase.auth.admin.invite_user_by_email(
                    email,
                    options = {
                        "data": {
                            "shop_id": shop_id,
                            "commission_rate": commission_rate,
                        }
                    }
                    )
  
                return {"Message": "Invitation sent successfully"}
        except Exception as e:
            print(f"Error: {e}")
            raise e

    #VIEWABLE TO PUBLIC, OWNER, AND TECHS
    def get_tech_attendance_count(self, uuid: str, shopID: int, day: str, close_t: str) -> int:
        """
        Counts the techs who clocked in at a shop during its open hours on a given day

        Args:
            uuid (str): user identification
            shopID (int): shop identification number
            day (str): e.g. "2026-09-20" or "09/20/2026"
            close_t (str): when the shop closes, HH:MM or HH:MM:SS

        Returns:
            int: the number of different techs who clocked in between open_t and close_t.
                A tech who clocked in more than once is counted once

        Raises:
            ValueError: if the day or a time is in an invalid format
            Exception: if query fails
        """
        try:
            if not is_owner(uuid, shopID):
                raise ValueError("Invalid access")
            
            # Parsed as server-local time, then converted to UTC to match check_in
            day_prior = datetime.strptime(convert_date(day), "%Y-%m-%d") - timedelta(days=1)
            day_prior = day_prior.strftime("%Y-%m-%d")

            day_start = convert_date_time(day_prior, close_t).astimezone(timezone.utc)
            day_end = convert_date_time(day, close_t).astimezone(timezone.utc)

            response = (
                supabase.table("tech_attendance")
                .select("tech_id")
                .eq("shop_id", shopID)
                .gte("check_in", day_start.isoformat())
                .lte("check_in", day_end.isoformat())
                .is_("check_out", None)  # Only consider techs who haven't checked out yet
                .execute()
            )

            return len({record["tech_id"] for record in response.data})

        except Exception as e:
            print(f"Error retrieving tech attendance for shop {shopID} on {day}")
            raise e

#TODO: TEST THIS METHOD
    def get_priority_queue(self, uuid: str, shop_id: int, date: str, shop_tz: str) -> list:
        """
        Retrieves the tech priority queue for a shop on a given day, ordered by priority score

        Args:
            uuid (str): user identification
            shop_id (int): shop identification number
            date (str): e.g. "2026-09-20" or "09/20/2026"
            shop_tz(str): shop timezone
        Returns:
            list: tech attendance records sorted by ascending priority_score. Each record
                contains tech_id, turns, status, the tech's user info (user_id, first_name,
                last_name), and the tech's skill names

        Raises:
            ValueError: if the user is not the shop owner
            ValueError: if the date is in an invalid format
            Exception: if query fails
        """
        #check if owner
        #check list by ascending
        try:
            if not is_owner(uuid, shop_id):
                raise ValueError("Incorrect shop")

            if not verify_date_format(date):
                date = convert_date(date)
 
            #TODO: CONVERT DATE STORAGE TO LOCAL TIME
            tz = ZoneInfo(shop_tz)
            date_start = convert_date_time(date, "00:00").replace(tzinfo = tz)
            date_end = convert_date_time(date, "23:59:59").replace(tzinfo = tz)

            response = (
                self.supabase.table("tech_attendance")
                .select("tech_id, turns, status, techs(users(user_id, first_name, last_name), tech_skills(skills(name)))")
                .eq("shop_id", shop_id)
                .gte("check_in", date_start.isoformat())
                .lte("check_in", date_end.isoformat())
                .is_("check_out", "null")
                .order("priority_score")
                .execute()
            )

            return response.data
        
        except Exception as e:
            raise e