from django.shortcuts import render
from .models import LearningMaterial
from accounts.models import Teacher

def upload_material(request):
    if request.method=="POST":
        teacher=Teacher.objects.first()
        LearningMaterial.objects.create(
            teacher=teacher,
            title=request.POST['title'],
            description=request.POST['description'],
            file=request.FILES['file']
        )
    return render(request,'upload_material.html')

def student_materials(request):
    materials=LearningMaterial.objects.all()
    return render(request,'student_materials.html',{'materials':materials})
