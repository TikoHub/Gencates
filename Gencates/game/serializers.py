from rest_framework import serializers
from .models import Cat, UserProfile, Incubator, Storage, Crossbreeder, IncomeRoom, HibernationRoom, Building, Tile


class CatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cat
        fields = '__all__'


class TileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tile
        fields = '__all__'


class BuildSerializer(serializers.ModelSerializer):
    class Meta:
        model = Building
        fields = '__all__'


class UserProfileSerializer(serializers.ModelSerializer):
    tiles = TileSerializer(many=True, read_only=True)
    builds = BuildSerializer(many=True, read_only=True)

    class Meta:
        model = UserProfile
        fields = '__all__'


class IncubatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incubator
        fields = '__all__'


class StorageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Storage
        fields = '__all__'


class CrossbreederSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crossbreeder
        fields = '__all__'


class IncomeRoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncomeRoom
        fields = '__all__'


class HibernationRoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = HibernationRoom
        fields = '__all__'


