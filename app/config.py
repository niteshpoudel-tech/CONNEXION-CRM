class Config:
    SECRET_KEY = "supersecretkey"

    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:@localhost/connexion_crm"
    SQLALCHEMY_TRACK_MODIFICATIONS = False