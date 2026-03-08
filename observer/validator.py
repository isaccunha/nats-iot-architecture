import pandera.pandas as pa
import pandas as pd

class Validator:
    """
    Dynamically constructs a Pandera DataFrameSchema from a JSON definition
    and validates incoming IoT payloads against strict business rules.
    """

    def __init__(self):
        """
        Initializes the Validator with an empty schema.
        """
        self.schema = None
        
    def build_schema(self, schema_json: dict):
        """
        Parses a JSON dictionary into a strict Pandera DataFrameSchema.
        
        Args:
            schema_json (dict): The dictionary containing column definitions, 
                                data types, and constraint checks.
        """
        # Create a copy to safely manipulate the dictionary
        schema_kwargs = schema_json.copy()
        columns_config = schema_kwargs.pop("columns", {})
        columns = {}
        
        # Iterate through each column defined in the JSON schema
        for col_name, col_props in columns_config.items():
            checks = []
            dtype = col_props.get("dtype", "str")

            # Dynamically map string check names from JSON to Pandera Check methods
            if "checks" in col_props:
                for check_name, check_arg in col_props["checks"].items():
                    if hasattr(pa.Check, check_name):
                        checks.append(getattr(pa.Check, check_name)(check_arg))

            # Define the Pandera Column with its constraints
            columns[col_name] = pa.Column(
                dtype=dtype,
                checks=checks,
                nullable=col_props.get("nullable", True),
                unique=col_props.get("unique", False),
                coerce=col_props.get("coerce", schema_kwargs.get("coerce", False))
            )
            
        # Compile the final schema with all columns and strictness settings
        self.schema = pa.DataFrameSchema(
            columns=columns,
            **schema_kwargs
        )

    def validate(self, payload):
        """
        Validates a single message payload against the compiled schema.
        
        Args:
            payload (dict): The incoming data dictionary from the IoT asset.
            
        Returns:
            tuple: (True, clean_data_dict) if valid, or (False, error_message_str) if invalid.
        """
        if self.schema is None:
            raise Exception("Missing a schema. Call build_schema() before validating.")
        else:
            try:
                # Convert the single payload into a 1-row DataFrame for Pandera
                df = pd.DataFrame([payload])
                
                # Validate and potentially coerce data types
                valid_df = self.schema.validate(df)
                
                # Convert the validated row back to a standard Python dictionary
                return (True, valid_df.to_dict(orient="records")[0])
                
            except pa.errors.SchemaError as e:
                # Catch the Pandera error and return it as a string for logging
                return (False, str(e))