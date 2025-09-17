### Instructions to upload data to Railway volumn from Google drive

# 1. zip the file
# 2. make the file publicly available on GDrive
# 3. get the file ID from the GDrive share link
# 4. ssh into railway and go to the volume directory
# 4. use the file ID in the gdown command below
# 5. unzip the file in the Railway volume


# E.G.
# gdown --id 16quNZu1F5tooDccxfTbF8QSlWNlAFhTR -O /data/my_dataset.zip