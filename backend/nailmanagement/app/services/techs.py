from nailmanagement.app.db.supabase_client import supabase
from nailmanagement.app.services.utils import generate_tech_pin, hash_pin, verify_date_format, verify_pin
from nailmanagement.app.services.db_helpers import get_user_id, get_owner_id, is_tech, is_owner
from datetime import datetime, timezone, timedelta
class Techs:
    def __init__(self):
        self.supabase = supabase

    def register_tech(self, shop_id: int, user_id: int, commission_rate: int):
        """
        Registers a tech for a specific shop by generating a pin and inserting the tech information into the database table.
        Does nothing if the user is already a tech for the shop

        Args:
            shop_id (int): The ID of the shop
            user_id (int): The ID of the tech user
            commission_rate (int): The commission rate for the tech

        Returns:
            APIResponse: The response from the database insert operation, or None if the tech is already registered

        Raises:
            Exception: If there is an error during the registration process
        """
        #check if tech already exists
        try:
            tech = (
                supabase.table("techs")
                .select("user_id, shop_id")
                .eq("user_id", user_id)
                .eq("shop_id", shop_id)
                .execute().data
            )

            if tech:
                return 

            pin = generate_tech_pin()
            hashed_pin = hash_pin(pin)

            print(f"Generated pin for tech {user_id} in shop {shop_id}: {pin}")

            response = (
                supabase.table("techs")
                .insert({
                    "shop_id": shop_id,
                    "user_id": user_id,
                    "commission_rate": commission_rate,
                    "pin_hash": hashed_pin
                })
                .execute()
            )

            return response

        except Exception as e:
            print(f"Error registering tech for shop {shop_id}")
            raise e

    
    def generate_new_pin(self, uuid: str, shop_id: int, current_pin: str = None):
        """
        Generates a new pin for a specific tech user in a specific shop and stores its hash in the database.
        If the tech already has a pin, the current pin must be provided and correct

        Args:
            uuid (str): The UUID of the tech user
            shop_id (int): The ID of the shop
            current_pin (str, optional): The tech's current pin, required if a pin is already set

        Returns:
            APIResponse: The response from the database update operation

        Raises:
            ValueError: If the user is not found, the user is not a tech for the shop, or the current pin is incorrect
            Exception: If there is an error during the update process
        """
        try:
            user_id = get_user_id(uuid)
            if user_id == -1:
                raise ValueError("User not found")
            
            if is_tech(user_id, shop_id) is False:
                raise ValueError("User is not a tech for this shop")
            
            data = (
                    supabase.table("techs")
                    .select("pin_hash")
                    .eq("shop_id", shop_id)
                    .eq("user_id", user_id)
                    .execute().data[0]
                )
            
            if data.get("pin_hash"):
                verified = verify_pin(current_pin, data["pin_hash"])
                if not verified:
                    raise ValueError("Current pin is incorrect")
                
            pin = generate_tech_pin()
            
            hashed_pin = hash_pin(pin)

            #TODO: Send pin to tech via email or sms
            print(f"Generated new pin for tech {uuid} in shop {shop_id}: {pin}")

            response = (
                supabase.table("techs")
                .update({"pin_hash": hashed_pin})
                .eq("user_id", user_id)
                .eq("shop_id", shop_id)
                .execute()
            )

            return response

        except Exception as e:
            print(f"There was an error updating tech pin : {e}")
            raise e

    def get_tech_shops(self, uuid: str):
        """
        Retrieves the shops associated with a specific tech user by querying the database table

        Args:
            uuid (str): The UUID of the tech user

        Returns:
            list: List of dicts with shop_id, commission_rate and the shop name, or an empty list if the tech has no shops

        Raises:
            ValueError: If the user is not found
            Exception: If there is an error during the retrieval process
        """
        try:
            userID = get_user_id(uuid)

            if userID == -1:
                raise ValueError("User not found")
            
            response = (
                supabase.table("techs")
                .select("shop_id, commission_rate, shops(name)")
                .eq("user_id", userID)
                .execute()
            )

            if not response.data:
                return []

            return response.data
        
        except Exception as e:
            print(f"Error retrieving shops for tech {uuid}")
            raise e

    def clock_in_tech(self, uuid: str, tech_id: int, shop_id: int, pin: str):
        """
        Clocks in a tech for a specific shop by verifying the tech's pin and inserting a check-in record into the database.
        The priority score is the number of techs already clocked in today, so earlier techs get a lower score

        Args:
            uuid (str): The UUID of the shop owner
            tech_id (int): The ID of the tech clocking in
            shop_id (int): The ID of the shop
            pin (str): The pin entered by the tech

        Returns:
            APIResponse: The response from the database insert operation

        Raises:
            ValueError: If the user does not own the shop, the tech is not found in the shop, the pin is incorrect, or the tech is already clocked in today
            Exception: If there is an error during the clock-in process
        """
        try:
            if not is_owner(uuid, shop_id): #correct shop if the uuid is the owner_id
                raise ValueError("Incorrect shop")

            if not self.__verify_tech_by_pin(tech_id, shop_id, pin):
                raise ValueError("Incorrect pin")
            
            current = datetime.now(timezone.utc)
            now = current.isoformat()

            records = self.__get_techs_attendance(shop_id, current.date().isoformat()) #get the records to calculate priority score and check attendance
            if any(r["tech_id"] == tech_id for r in records):
                raise ValueError("Tech is already in the record")
            
            priority_score = len(records)

            response = (
                supabase.table("tech_attendance")
                .insert({
                    "tech_id": tech_id,
                    "shop_id": shop_id,
                    "check_in": now,
                    "priority_score": priority_score
                })
                .execute()
            )

            return response

        except Exception as e:
            print(f"Error signing in tech {tech_id} for shop {shop_id} : {e}")
            raise e

    def clock_out_tech(self, uuid: str, tech_id: int, shop_id: int, pin: str):
        """
        Clocks out a tech for a specific shop by verifying the tech's pin and setting the check-out time on the tech's latest attendance record

        Args:
            uuid (str): The UUID of the shop owner
            tech_id (int): The ID of the tech clocking out
            shop_id (int): The ID of the shop
            pin (str): The pin entered by the tech

        Returns:
            APIResponse: The response from the database update operation

        Raises:
            ValueError: If the user does not own the shop, the tech is not found in the shop, the pin is incorrect, the tech has no attendance record, or the tech is already clocked out
            Exception: If there is an error during the clock-out process
        """
        try:
            if not is_owner(uuid, shop_id):
                raise ValueError("Incorrect shop")

            if not self.__verify_tech_by_pin(tech_id, shop_id, pin):
                raise ValueError("Incorrect pin")
            

            # Get the latest check-in record for the tech
            attendance_record = (
                supabase.table("tech_attendance")
                .select("*")
                .eq("tech_id", tech_id)
                .eq("shop_id", shop_id)
                .order("check_in", desc=True)
                .limit(1)
                .execute().data
            )

            if not attendance_record:
                raise ValueError("No active check-in record found for this tech")
            
            attendance_record = attendance_record[0]
            if attendance_record["check_out"]:
                raise ValueError("Already clocked out")
            
            now = datetime.now(timezone.utc).isoformat()
            # Update the check-out time
            response = (
                supabase.table("tech_attendance")
                .update({
                    "check_out": now,
                })
                .eq("attendance_id", attendance_record["attendance_id"])
                .execute()
            )

            return response

        except Exception as e:
            print(f"Error signing out tech: {e}")
            raise e


    def get_tech_attendance(self, uuid: str, shop_id: int, date: str = None):
        """
        Retrieves the attendance records for a specific tech user in a specific shop on a specific date

        Args:
            uuid (str): The UUID of the tech user
            shop_id (int): The ID of the shop
            date (str, optional): The date for which to retrieve attendance records, YYYY-MM-DD format. If None, retrieves records for the current UTC date

        Returns:
            list: List of attendance records for the tech user in the shop on the specified date, or an empty list if there are none

        Raises:
            ValueError: If the user is not found, the user is not a tech for the shop, or the date format is invalid
            Exception: If there is an error during the retrieval process
        """
        try:
            user_id = get_user_id(uuid)

            if user_id == -1:
                raise ValueError("User not found")

            if not is_tech(user_id, shop_id):
                raise ValueError("User is not a tech for this shop")

            if date is not None and verify_date_format(date) is False:
                raise ValueError("Date format is invalid. Please use YYYY-MM-DD format.")
        
            data = (
                supabase.table("techs")
                .select("tech_id")
                .eq("shop_id", shop_id)
                .eq("user_id", user_id)
                .execute().data[0]
            )

            tech_id = data["tech_id"]

            # Get attendance records for the tech on the specified date
            if date is None:
                date = datetime.now(timezone.utc).date().isoformat()

            date_start = f"{date}T00:00:00Z"
            date_end = f"{date}T23:59:59Z"

            attendance_records = (
                supabase.table("tech_attendance")
                .select("*")
                .eq("tech_id", tech_id)
                .eq("shop_id", shop_id)
                .gte("check_in", date_start)
                .lte("check_in", date_end)
                .execute().data
            )

            return attendance_records

        except Exception as e:
            print(f"Error retrieving attendance records for tech {user_id} in shop {shop_id} on date {date} : {e}")
            raise e

    def add_tech_skills(self, uuid: str, shop_id: int, skill_ids: list):
        """
        Adds skills to a specific tech user in a specific shop by inserting the skill information into the database table
        
        Args:
            uuid (str): The UUID of the tech user
            shop_id (int): The ID of the shop
            skill_ids (list): List of skill IDs to add to the tech user

        Returns:
            APIResponse: The response from the database insert operation

        Raises:
            ValueError: If the user is not found or the user is not a tech for the shop
            Exception: If there is an error during the insertion process
        """
        try:
            user_id = get_user_id(uuid)

            if user_id == -1:
                raise ValueError("User not found")
            
            if not is_tech(user_id, shop_id):
                raise ValueError("User is not a tech for this shop")

            data = (
                supabase.table("techs")
                .select("tech_id")
                .eq("shop_id", shop_id)
                .eq("user_id", user_id)
                .execute().data[0]
            )

            tech_id = data["tech_id"]

            # Insert skills for the tech
            skill_records = [{"tech_id": tech_id, "skill_id": skill_id} for skill_id in skill_ids]

            response = (
                supabase.table("tech_skills")
                .insert(skill_records)
                .execute()
            )

            return response

        except Exception as e:
            print(f"Error adding skills for tech {user_id} in shop {shop_id} : {e}")
            raise e

    def remove_tech_skill(self, uuid: str, shop_id: int, skill_id: int):
        """
        Removes a skill from a specific tech user in a specific shop by deleting the skill information from the database table

        Args:
            uuid (str): The UUID of the tech user
            shop_id (int): The ID of the shop
            skill_id (int): The ID of the skill to remove

        Returns:
            APIResponse: The response from the database delete operation

        Raises:
            ValueError: If the user is not found or the user is not a tech for the shop
            Exception: If there is an error during the deletion process
        """
        try:
            user_id = get_user_id(uuid)

            if user_id == -1:
                raise ValueError("User not found")

            if not is_tech(user_id, shop_id):
                raise ValueError("User is not a tech for this shop")

            data = (
                supabase.table("techs")
                .select("tech_id")
                .eq("shop_id", shop_id)
                .eq("user_id", user_id)
                .execute().data[0]
            )

            tech_id = data["tech_id"]

            # Delete the skill for the tech
            response = (
                supabase.table("tech_skills")
                .delete()
                .eq("tech_id", tech_id)
                .eq("skill_id", skill_id)
                .execute()
            )

            return response

        except Exception as e:
            print(f"Error removing skill for tech {user_id} in shop {shop_id} : {e}")
            raise e

    def get_tech_profile(self, tech_id: int):
        """
        Retrieves a tech's profile

        Args:
            tech_id (int): The ID of the tech

        Returns:
            dict: The tech's first_name, last_name, email and phone

        Raises:
            Exception: If the tech is not found or the query fails
        """
        try:
            user_profile = (
                supabase.table("techs")
                .select("users(first_name, last_name, email, phone)")
                .eq("tech_id", tech_id)
                .execute()
            )

            return user_profile.data[0]["users"]
        except Exception as e: 
            print(f"Error retrieving tech profile")
            raise e


    def __verify_tech_by_pin(self, tech_id: int, shop_id: int, pin: str) -> bool:
        """
        Verifies the provided pin for a specific tech in a specific shop by comparing it with the stored pin hash in the database

        Args:
            tech_id (int): The ID of the tech
            shop_id (int): The ID of the shop
            pin (str): The pin entered by the tech

        Returns:
            bool: True if the pin is correct, False otherwise

        Raises:
            ValueError: If the tech is not found in the shop
            Exception: If there is an error during the retrieval process
        """
        try:
            
            data = (
                self.supabase.table("techs")
                .select("pin_hash")
                .eq("shop_id", shop_id)
                .eq("tech_id", tech_id)
                .execute()
            )
            if not data.data:
                raise ValueError("Tech not found")

            if not verify_pin(pin, data.data[0]["pin_hash"]): #verifies pin with the input in the first param and the hashed in the second
                return False
            
            return True

        except Exception as e:
            print(f"Error verifying tech")
            raise e
        
    def __get_techs_attendance(self, shop_id: int, date: str) -> list:
        """
        Retrieves the attendance records of all techs in a specific shop on a specific date

        Args:
            shop_id (int): The ID of the shop
            date (str): The date to retrieve attendance records for, YYYY-MM-DD format

        Returns:
            list: List of attendance records for the shop on the specified date, or an empty list if there are none

        Raises:
            Exception: If there is an error during the retrieval process
        """
        try:
            # Get attendance records for the tech on the specified date
            date_start = f"{date}T00:00:00Z"
            date_end = f"{date}T23:59:59Z"

            attendance_records = (
                self.supabase.table("tech_attendance")
                .select("*")
                .eq("shop_id", shop_id)
                .gte("check_in", date_start)
                .lte("check_in", date_end)
                .execute().data
            )

            return attendance_records
        except Exception as e:
            print(f"Error retrieving techs attendance")
            raise e