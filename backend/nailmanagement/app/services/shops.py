from nailmanagement.app.db.supabase_client import supabase
import time
from nailmanagement.app.services.utils import convert_date, hash_pin, verify_pin, valid_phone, valid_weekdays, verify_date_format, convert_date_time, convert_time
from nailmanagement.app.services.db_helpers import get_user_id, get_owner_id, is_owner, is_tech, is_user
from nailmanagement.app.services.techs import Techs
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, available_timezones

class Shops:
    def __init__(self):
        self.supabase = supabase
    #EDITING SHOP INFO
    def register_shop(self, uuid: str, name: str, phone: str, address: str, email: str, business_hours: list, pin: str, shop_tz: str):
        """
        Registers a new shop owned by the user and inserts its business hours.

        Args:
            uuid (str): Supabase Auth id of the user registering the shop (becomes the owner)
            name (str): Shop name, at most 100 characters
            phone (str): Shop phone number
            address (str): Shop address
            email (str): Shop email
            business_hours (list): One dict per open day, each with "day" (weekday name),
                "open" and "close" (times accepted by convert_time)
            pin (str): 5-digit shop PIN; stored hashed with bcrypt
            shop_tz (str): IANA timezone name, e.g. "America/New_York"

        Returns:
            dict: Newly created row from the shops table

        Raises:
            ValueError: If the user is not found, the name is too long, or the phone, PIN,
                timezone or a weekday is invalid
            Exception: If the shop or business hours insert fails; if the shop row was
                already created, it is deleted before the exception is re-raised
        """

        self.__validify_shop_registration(uuid, name, phone, pin, shop_tz)

        for hours in business_hours:
            if not (valid_weekdays(hours["day"])):
                raise ValueError("Weekday is not recognized")
        
        hashed_pin = hash_pin(pin)
        shop = None

        try:
            user_id = get_user_id(uuid)

            shop = (
                self.supabase.table("shops")
                .insert({"name": name, "phone": phone, "pin": hashed_pin, "address": address, "email": email, "owner_id": user_id, "tz": shop_tz})
                .execute()
            )

            for hours in business_hours:
                hours["shop_id"] = shop.data[0]["shop_id"]
                hours["open"] = convert_time(hours["open"])
                hours["close"] = convert_time(hours["close"])

            self.__insert_business_hours(business_hours)

            return shop.data[0]
        
        except Exception as e:
            if shop is not None:
                shop_id = shop.data[0]["shop_id"]
                try:
                    self.supabase.table("shops").delete().eq("shop_id", shop_id).execute()
                except Exception as cleanup_error:
                    print(f"Cleanup failed for shop {shop_id}: {cleanup_error}")
            print(f"Error registering shop: {e}")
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

    def __insert_business_hours(self, business_hours: list):
        """
        Inserts a shop's business hours into the business_hours table.

        Args:
            business_hours (list): One dict per open day, each with "shop_id", "day",
                "open" and "close" already set and converted

        Returns:
            APIResponse: Supabase response from the insert

        Raises:
            Exception: If the insert fails
        """
        shop_business_hours = (
            self.supabase.table("business_hours")
            .insert(business_hours)
            .execute()
        )

        return shop_business_hours

    def __validify_shop_registration(self, uuid: str, name: str, phone: str, pin: str, shop_tz: str) -> bool:
        """
        Validates the input for register_shop.

        Args:
            uuid (str): Supabase Auth id of the user registering the shop
            name (str): Shop name, at most 100 characters
            phone (str): Shop phone number
            pin (str): Shop PIN, exactly 5 digits
            shop_tz (str): IANA timezone name, e.g. "America/New_York"

        Returns:
            bool: True if every check passes

        Raises:
            ValueError: If the user is not found, the name is too long, or the phone,
                PIN or timezone is invalid
        """

        if not is_user(uuid):
            raise ValueError("User not found")
        #CHECK NAME
        if len(name) > 100:
            raise ValueError("Name of shop is too long")
        
        #CHECK PHONE NUMBER
        if not valid_phone(phone):
            raise ValueError("Incorrect phone number format")
        
        if len(pin) != 5 or not pin.isdigit():
            raise ValueError("PIN must be exactly 5 digits")

        if shop_tz not in available_timezones():
            raise ValueError("Timezone not recognized")

        return True
        
            