from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from SmartEventApp.models import Interest

class Command(BaseCommand):
    help = "Add individual interests to the database"

    def handle(self, *args, **kwargs):
        # Individual interests to add
        interests = [
            {"name": "Photography", "description": "Discover the art of capturing moments. Join photography enthusiasts to exchange tips, attend photo walks, and improve your skills with a camera."},
            {"name": "Hiking", "description": "Connect with others to explore trails, mountains, and scenic views in group hikes and outdoor excursions."},
            {"name": "Outdoors", "description": "For those who love the outdoors. Engage in camping, nature walks, and outdoor adventures."},
            {"name": "Cooking", "description": "A community for food lovers who enjoy creating, tasting, and experimenting with flavors."},
            {"name": "Culinary Arts", "description": "Learn and explore various culinary techniques, recipes, and the art of cooking."},
            {"name": "Technology", "description": "Stay updated with the latest in technology. Discuss new releases, trends, and innovations."},
            {"name": "Gadgets", "description": "For gadget enthusiasts who love discussing new tech gadgets and devices."},
            {"name": "Literature", "description": "Connect with book lovers to share favorite novels, stories, and authors."},
            {"name": "Book Club", "description": "Join reading sessions and discussions on selected books."},
            {"name": "Art", "description": "Express creativity through various forms of art, including painting, drawing, and sculpture."},
            {"name": "Crafts", "description": "Participate in workshops and learn crafting techniques like knitting, origami, and more."},
            {"name": "Fitness", "description": "For those passionate about fitness, join classes and share tips on leading a healthier lifestyle."},
            {"name": "Wellness", "description": "Focus on mental and physical well-being through group activities and discussions."},
            {"name": "Music", "description": "Join music enthusiasts to explore different genres and share favorite artists and songs."},
            {"name": "Concerts", "description": "Stay updated on live concerts and music events."},
            {"name": "Travel", "description": "For travel enthusiasts, share tips and experiences exploring new destinations."},
            {"name": "Exploration", "description": "Discover and discuss adventurous places and off-the-beaten-path locations."},
            {"name": "Gaming", "description": "A group for gamers to connect, discuss games, and organize tournaments."},
            {"name": "Esports", "description": "Join esports fans to stay updated on events, teams, and games."},
            {"name": "Environmental Awareness", "description": "Engage with eco-conscious individuals who care about sustainability and conservation."},
            {"name": "Fashion", "description": "For fashion enthusiasts to discuss trends, styles, and personal aesthetics."},
            {"name": "Style", "description": "Explore and share styling tips, outfits, and fashion inspirations."},
            {"name": "Yoga", "description": "Join others in practicing yoga, mindfulness, and meditation for physical and mental well-being."},
            {"name": "Mindfulness", "description": "A community focused on meditation, mindfulness practices, and stress relief techniques."},
            {"name": "Running", "description": "For runners of all levels to organize group runs, marathons, and track their progress together."},
            {"name": "Cycling", "description": "Connect with cycling enthusiasts to explore routes and participate in group cycling events."},
            {"name": "Gardening", "description": "For those with a green thumb. Share gardening tips, plant care, and organize plant swap events."},
            {"name": "Pet Lovers", "description": "A community for pet owners to share experiences, tips, and organize pet-friendly meetups."},
            {"name": "Photography Editing", "description": "Learn and exchange tips on photo editing software, techniques, and post-processing."},
            {"name": "Social Impact", "description": "For those passionate about making a difference. Organize community service events and volunteer activities."},
            {"name": "Film & Movies", "description": "Join film enthusiasts for movie screenings, discussions, and exploring cinema from around the world."},
            {"name": "Board Games", "description": "A group for board game lovers to gather, play, and explore new tabletop games."},
            {"name": "Chess", "description": "Connect with chess players to improve skills, play games, and organize tournaments."},
            {"name": "History", "description": "For history buffs interested in exploring historical events, documentaries, and discussions."},
            {"name": "Science", "description": "Engage with science enthusiasts to discuss new discoveries, theories, and breakthroughs."},
            {"name": "Space Exploration", "description": "A group dedicated to space enthusiasts interested in astronomy, space missions, and the cosmos."},
            {"name": "Languages", "description": "Join language learners to practice speaking, organize language exchanges, and explore cultures."},
            {"name": "Comedy", "description": "Enjoy humor with others, attend stand-up shows, comedy events, and share laughs."},
            {"name": "DIY Projects", "description": "A group for DIY enthusiasts to share projects, techniques, and host crafting sessions."},
            {"name": "Photography Nature", "description": "Focus on capturing the beauty of nature. Join nature photography events and walks."},
            {"name": "Startup & Entrepreneurship", "description": "Connect with entrepreneurs, discuss ideas, and network with like-minded individuals."},
            {"name": "Public Speaking", "description": "For those looking to improve public speaking skills, join practice sessions and events."},
            {"name": "Business Networking", "description": "A community for professionals to network, share insights, and collaborate on projects."},
            {"name": "Dance", "description": "Explore dance styles, organize classes, and join dance lovers to learn new moves."},
            {"name": "Martial Arts", "description": "For martial arts enthusiasts interested in practicing techniques and organizing sparring sessions."},
            {"name": "Home Improvement", "description": "Join others interested in home renovations, decor ideas, and DIY projects."},
            {"name": "Investing", "description": "A group for investors to discuss markets, strategies, and financial tips."},
            {"name": "Astronomy", "description": "For those fascinated by the universe. Join stargazing events, astronomy discussions, and telescope viewing sessions."},
            {"name": "Baking", "description": "A community for baking enthusiasts to share recipes, host bake-offs, and exchange techniques."},
            {"name": "Writing & Poetry", "description": "For writers and poets to share work, get feedback, and host creative writing sessions."},
            {"name": "Programming", "description": "Connect with coders to learn languages, solve problems, and work on programming projects."},
            {"name": "Environmental Science", "description": "A community for those interested in environmental research, eco-initiatives, and sustainability."},
            {"name": "Urban Exploration", "description": "For explorers interested in discovering hidden urban gems and unique locations."},
            {"name": "Minimalism", "description": "Join minimalists to discuss decluttering, sustainable living, and simple lifestyle practices."},
            {"name": "Wine Tasting", "description": "For wine enthusiasts to attend tastings, explore vineyards, and learn about different varieties."},
            {"name": "Craft Beer", "description": "A group for craft beer lovers to explore breweries, organize tastings, and learn about brewing."},
            {"name": "Health & Nutrition", "description": "Focus on healthy eating, nutrition tips, and cooking for a balanced diet."},
            {"name": "Urban Gardening", "description": "A community focused on city gardening, balcony planting, and sustainable urban farming practices."},
            {"name": "Education", "description": "For educators and learners to discuss teaching methods, education trends, and lifelong learning."},
            {"name": "Parenting", "description": "Join other parents to share experiences, tips, and organize family-friendly events."},
            {"name": "Digital Art", "description": "Explore digital art techniques, tools, and collaborate with other digital artists."},
            {"name": "Architecture", "description": "For architecture enthusiasts to explore building designs, trends, and architectural tours."},
            {"name": "Real Estate", "description": "Connect with real estate enthusiasts to discuss market trends, investment tips, and property ideas."},
            {"name": "Podcasts", "description": "For podcast lovers to share recommendations, discuss episodes, and attend live podcast recordings."},
        ]

        # Get an admin user to assign as the creator of the interests (modify if needed)
        admin_user = User.objects.filter(is_superuser=True).first()

        # Iterate over each interest and create it if it doesn’t already exist
        for interest_data in interests:
            interest, created = Interest.objects.get_or_create(
                InterestName=interest_data["name"],
                defaults={
                    "InterestDescription": interest_data["description"],
                    "CreatedBy": admin_user
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Added interest: {interest.InterestName}"))
            else:
                self.stdout.write(self.style.WARNING(f"Interest already exists: {interest.InterestName}"))
