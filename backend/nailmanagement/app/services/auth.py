from nailmanagement.app.db.supabase_client import supabase
import re
from nailmanagement.app.services.utils import valid_phone, valid_email, valid_password
class UserAuthentication:
    def __init__(self):
        self.supabase = supabase
    def sign_up(self, first_name: str, last_name: str, phone: str, email: str, password: str, uuid = None) -> dict:
        """
        Registers a new user and inserts their profile into the users table.

        If uuid is None, creates the account in Supabase Auth first and uses the new auth
        user's id. If uuid is given (invited user already in Supabase Auth), skips account
        creation and the password check, and only inserts the profile row.

        Args:
            first_name (str): User's first name
            last_name (str): User's last name
            phone (str): User's phone number
            email (str): User's email (format: email@example.com)
            password (str): User's password; must meet valid_password requirements.
                Ignored when uuid is given.
            uuid (str, optional): Existing Supabase Auth user id for invited users. Defaults to None.

        Returns:
            dict: Newly created row from the users table

        Raises:
            ValueError: If the phone is invalid, or (when uuid is None) the password is invalid
                or Supabase Auth fails to create the user
            Exception: If the insert into the users table fails
        """
        
        #PHONE CHECK
        if not valid_phone(phone):
            raise  ValueError("Phone number is not in the correct format")

        if uuid is None:
        #REGISTERS AUTHENTICATION TO SUPABASE
            if password is None or not valid_password(password):
                raise ValueError("Password does not meet requirements")
            #TODO: validate email through email
            
            auth = self.supabase.auth.sign_up(
                {
                    "email": email, #format: email@example.com
                    "password": password
                }
            )
            
            if auth.user is None:
                raise ValueError("Error registering account")

            uuid = auth.user.id

        #ADD ACCOUNT TO TABLE
        try: 
            response = (
                self.supabase.table("users")
                .insert({"uuid": uuid, "email": email, "first_name": first_name, "last_name": last_name, "phone": phone})
                .execute()
            )
            return response.data[0]
        
        except Exception as e:
            print(f"Error completing account registration, {e}")
            raise e


    def login(self, email: str, password: str):
        """
        Signs in new user with Supabase Auth.

        Args:
            email (str): The user's email address
            password (str): The user's password

        Returns:
            dict: {"session": Supabase session (None if the email isn't confirmed),
                   "user": Supabase auth user, "profile": the user's row from the users table}

        Raises:
            ValueError: If the user has no row in the users table
            Exception: If Supabase rejects the credentials
        """
        try:

            response = self.supabase.auth.sign_in_with_password(
                {
                    "email": email,
                    "password": password
                }
            )
            if response is None:
                raise ValueError("Error signing in")

            profile = (
                self.supabase.table("users")
                .select("user_id", "email", "first_name", "last_name", "phone")
                .eq("uuid", response.user.id)
                .execute()
            )
            if not profile.data:
                raise ValueError("Error fetching user profile")

            return {"session": response.session, "user": response.user, "profile": profile.data[0]}
        
        except Exception as e:

            raise e


    def logout(self):
        """
        Sign out authenticated user

        Returns:
            dict: Success message
        """
    
        supabase.auth.sign_out()
        return {"message":"Successfully logged out"}

    def reset_password(self, email: str):
        """
            Prompts Supabase to send an reset email to user with URL to reset password page
        """
        self.supabase.auth.reset_password_for_email(
            email,
            {
                "redirect_to":"" #TODO: ADD REDIRECT URL
            }
        )


    # def update_user_password(self, new_password: str):
    #     """
    #     Updates user's password 

    #     Returns:
    #         UserResponse: Supabase user data object
    #     """
    #     if not valid_password(new_password):
    #         raise ValueError("Password does not meet requirements")
        
    #     try:

    #         response = supabase.auth.update_user(
    #             {"password": new_password}
    #         )

    #         return response
        
    #     except Exception as e:

    #         print("Updating user unsuccessful")

    #         raise e
        
    